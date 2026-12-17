import subprocess, sys
from concurrent.futures import ThreadPoolExecutor
F="ref:anchor/face.png"; C="ref:anchor/crew.png"; L="ref:anchor/lantern.png"
J={
"02":(6,"Dusk in the yokocho alley: the man in the navy suit walks to the izakaya, pushes the navy noren curtain aside with one hand and steps inside out of view. Fixed camera, gentle, slow.",["shots/02a.png",F]),
"03":(9,"Inside the izakaya: the coworkers at the table turn toward the camera and wave warmly, smiling, gesturing to the empty seat with a mug ready for him. Slow gentle push-in.",["shots/03.png",C]),
"04":(5,"Night office: the man switches off his monitor, rolls his shoulders, and looks out at the blurred city lights through the window. Very slow push-in, calm.",["shots/04.png",F]),
"05":(5,"Close-up: draft beer pours from the tap into a glass mug, foam rising up to the brim and settling, warm lantern light. Slow motion, fixed camera.",["shots/05.png"]),
"06":(5,"The faded sepia flashback of the young man carrying a wobbling stack of papers slowly blooms into full colour present day as he becomes his confident older self, smiling. Fixed camera, one continuous transformation.",["shots/06a.png","shots/06b.png"]),
"07":(5,"At his desk the man hands a small task card to the floating paper-lantern companion; it takes the card with its tiny hand, salutes, and its cyan eyes blink happily as it bobs in the air. Fixed camera.",["shots/07.png",F,L]),
"08":(5,"Izakaya wall clock: the clock hands spin fast forward while empty beer mugs pile up on the table below, time-lapse feeling, warm light. Fixed camera.",["shots/08.png"]),
"09":(5,"The man raises a round uchiwa fan like a samurai commander's saihai and points it around the table, playfully directing the food orders; coworkers laugh. Fixed camera.",["shots/09.png",F,C]),
"10":(9,"A birthday cake covered in many lit candles is placed in front of the man; he laughs and waves his hand to refuse counting them, coworkers cheering. Gentle slow push-in, candle flames flickering.",["shots/10.png",F,C]),
"11":(6,"The whole table raises their beer mugs and clinks them together in slow motion, foam splashing, joyful faces. Fixed camera.",["shots/11.png",F,C]),
"12":(5,"The man glances at his wristwatch, shrugs with a grin, and raises a hand to order one more drink. Fixed camera, medium shot.",["shots/12.png",F]),
"13":(10,"Inside the izakaya at night: the man slowly takes a sip of beer, lowers the mug, then turns his head to look out of the window at the night street, quiet and reflective. Slow push-in.",["shots/13a.png","shots/13b.png"]),
"15":(5,"In a clinic the doctor hands the man a paper health-check report; he reads it and does an exaggerated comic jolt of surprise, eyes wide, then laughs at himself. Fixed camera.",["shots/15.png",F]),
"16":(5,"Morning commuter train: the man pushes up his glasses and gazes out of the window at the sunrise over the city, light flickering across his face as the train moves. Fixed camera inside the train.",["shots/16.png",F]),
"17":(5,"Office daytime: the man takes off his name badge, slips it into his pocket, rolls up his sleeves and steps up to the whiteboard to join the young coworkers. Fixed camera.",["shots/17.png",F,C]),
"18":(5,"Office: the young coworker rushes past the camera hugging a stack of files, while in the background by the window the man calmly pours hot water in a slow hand-drip coffee. Fixed camera.",["shots/18.png",F,C]),
"19":(5,"Office: everyone and the floating paper-lantern companion work together around the long table, passing papers, laughing, the companion bobbing. Fixed camera.",["shots/19.png",F,C,L]),
"20":(5,"The whiteboard covered with a mass of red sticky notes: the team tears them off quickly, the board clears, and they high-five joyfully, the lantern companion bobbing. Fixed camera, one continuous take.",["shots/20a.png","shots/20b.png"]),
"22":(5,"Faded sepia memory: the young man sprints toward the last train at the station platform; the doors slide shut right in front of him and the train pulls away, he bends over panting. Fixed camera.",["shots/22.png",F]),
"23":(5,"Faded sepia memory: the young man walks home alone along the riverbank at night, stops, looks at the city night view across the river and smiles. Slow lateral camera.",["shots/23.png",F]),
"24":(5,"Morning light in front of the bathroom mirror: the man finds a single white hair, plucks at it, looks at it and breaks into a gentle smile. Fixed camera.",["shots/24.png",F]),
"25":(5,"Close-up: the man pours sake into a ceramic cup repaired with golden kintsugi lines; the gold catches the warm light. Slow push-in.",["shots/25.png"]),
"26":(9,"The man closes his eyes and makes a wish over the birthday cake, then opens his eyes and blows out all the candles in one breath; smoke curls up and coworkers clap. One continuous take.",["shots/26a.png","shots/26b.png"]),
"28":(8,"Everyone including the owner squeezes together for a group photo toast, mugs raised toward the camera, laughing, a phone flash goes off. Fixed camera.",["shots/28.png",F,C]),
"29":(6,"At the register the owner hands over a very long receipt that unrolls to the floor; the man points at himself and bursts out laughing, coworkers cheering. Fixed camera.",["shots/29a.png",F,C]),
"30":(6,"Snowy night: the man walks home alone along the riverbank, snow falling softly, breath visible, he looks up at the sky and smiles. Slow tracking shot from behind.",["shots/30b_riverwalk.jpg",F]),
}
def run(k):
    d,p,imgs=J[k]
    r=subprocess.run(["python3","../scripts/gen_v2.py",f"video/v720/{k}.mp4",str(d),"720p",p,*imgs],capture_output=True,text=True)
    return k,(r.stdout+r.stderr).strip()[-200:]
ks=[k for k in (sys.argv[1:] or J)]
with ThreadPoolExecutor(6) as ex:
    for k,o in ex.map(run,ks): print(k,o,flush=True)
