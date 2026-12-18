import asyncio
import json
import math
import time
import openvr
import websockets

PORT = 8765
TARGET_FPS = 60
TICK_INTERVAL = 1.0 / TARGET_FPS
METERS_TO_SOURCE = 39.3701

def openvr_mat_to_source(m):
    px = -m[2][3] * METERS_TO_SOURCE
    py = -m[0][3] * METERS_TO_SOURCE
    pz =  m[1][3] * METERS_TO_SOURCE

    fx, fy, fz =  m[2][2],  m[0][2], -m[1][2]
    ux, uy, uz = -m[2][1], -m[0][1],  m[1][1]
    rx, ry, rz = -m[2][0], -m[0][0],  m[1][0]

    xy_dist = math.hypot(fx, fy)
    if xy_dist > 1e-6:
        yaw = math.degrees(math.atan2(fy, fx))
        pitch = math.degrees(math.atan2(-fz, xy_dist))
        roll = math.degrees(math.atan2(-rz, uz))
    else:
        yaw = math.degrees(math.atan2(-rx, ry))
        pitch = math.degrees(math.atan2(-fz, xy_dist))
        roll = 0.0

    return (
        [round(px, 2), round(py, 2), round(pz, 2)],
        [round(pitch, 2), round(yaw, 2), round(roll, 2)],
    )

class OpenVRBridge:
    def __init__(self):
        self.last_sent = {}
        self.vr = openvr.init(openvr.VRApplication_Background)
        print("[OpenVR] Connected to SteamVR in Background Mode!")

    def read_state(self):
        poses = self.vr.getDeviceToAbsoluteTrackingPose(
            openvr.TrackingUniverseStanding,
            0.040,
            openvr.k_unMaxTrackedDeviceCount,
        )

        state = {}

        hmd_pose = poses[openvr.k_unTrackedDeviceIndex_Hmd]
        if hmd_pose.bPoseIsValid:
            pos, ang = openvr_mat_to_source(hmd_pose.mDeviceToAbsoluteTracking)
            state["h_pos"] = pos
            state["h_ang"] = ang

        left_idx = self.vr.getTrackedDeviceIndexForControllerRole(
            openvr.TrackedControllerRole_LeftHand
        )
        right_idx = self.vr.getTrackedDeviceIndexForControllerRole(
            openvr.TrackedControllerRole_RightHand
        )

        for prefix, idx in (("lh", left_idx), ("rh", right_idx)):
            if idx == openvr.k_unTrackedDeviceIndexInvalid or idx >= len(poses):
                continue

            c_pose = poses[idx]
            if c_pose.bPoseIsValid:
                pos, ang = openvr_mat_to_source(c_pose.mDeviceToAbsoluteTracking)
                state[f"{prefix}_pos"] = pos
                state[f"{prefix}_ang"] = ang

            ok, c_state = self.vr.getControllerState(idx)
            if ok:
                state[f"{prefix}_joy"] = [
                    round(c_state.rAxis[0].x, 2),
                    round(c_state.rAxis[0].y, 2),
                ]

                btn_mask = 0
                pressed = c_state.ulButtonPressed
                if pressed & (1 << openvr.k_EButton_SteamVR_Trigger):
                    btn_mask |= 1
                if pressed & (1 << openvr.k_EButton_Grip):
                    btn_mask |= 2
                if pressed & (1 << openvr.k_EButton_A):
                    btn_mask |= 4
                if pressed & (1 << openvr.k_EButton_ApplicationMenu):
                    btn_mask |= 8
                if pressed & (1 << openvr.k_EButton_SteamVR_Touchpad):
                    btn_mask |= 16

                state[f"{prefix}_btn"] = btn_mask

        delta = {}
        for k, v in state.items():
            if self.last_sent.get(k) != v:
                delta[k] = v
                self.last_sent[k] = v

        return delta

async def vr_handler(websocket, vr_bridge):
    print("[Python] Starfall connected to OpenVR Bridge!")
    ack_event = asyncio.Event()
    ack_event.set()

    async def receive_acks():
        try:
            async for _ in websocket:
                ack_event.set()
        except websockets.exceptions.ConnectionClosed:
            pass

    recv_task = asyncio.create_task(receive_acks())
    try:
        while True:
            loop_start = time.perf_counter()
            if ack_event.is_set():
                delta = vr_bridge.read_state()
                if delta:
                    ack_event.clear()
                    await websocket.send(json.dumps(delta))
            elapsed = time.perf_counter() - loop_start
            await asyncio.sleep(max(0.0, TICK_INTERVAL - elapsed))
    except websockets.exceptions.ConnectionClosed:
        print("[Python] Starfall disconnected.")
    finally:
        recv_task.cancel()

async def main():
    vr_bridge = OpenVRBridge()
    try:
        async with websockets.serve(lambda ws: vr_handler(ws, vr_bridge), "127.0.0.1", PORT):
            print("[Python] OpenVR WebSocket Server running on 127.0.0.1:"+str(PORT))
            await asyncio.Future()
    finally:
        openvr.shutdown()

if __name__ == "__main__":
    asyncio.run(main())
