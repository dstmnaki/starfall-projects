```
Vibecoded python script that reads vr tracking from openvr
i used Desktop+ to get my screen to be locked to my view in side by side mode, the starfall turns gmod's stereoscopy post process on, so that the view can be tossed to vr without having to render it myself in calcview hook
there are some left over debug lines, tho i'll keep those in as this is a library, if you wanna use this go ahead, this should work on any server, if you come across one with a url whitelist, just make sure 127.0.0.1 is whitelisted
or simply localhost, as this routes all the data through your own pc, tho no other client can access the websocket, that info gets sent to you first, then to server via net and from there to other clients, so this should be as secure as it can be

i don't take claim for the python code, tho the starfall side is entirely my code, well besides looking up how bits work

ports can be changed in line 8 of both the vr library and the python script
commands wise !c or !calibrate calibrates your height to match where the normal player's eye height should be, which i think was 62 units up, or 64
run *alias "voiceon" "+voicerecord"; alias "voiceoff" "-voicerecord"* at the start of your game session, starfall side handles voice chat with right controller's b button, or atleast on oculus controllers, i used quest 3s while making this

also, Desktop+ can be found on steam, and steamvr obviously, i used python 3.14 and 3.12 while testing, tho 3.14 is the one i ended up using in the end
python wise, requires openvr and websocket
```
