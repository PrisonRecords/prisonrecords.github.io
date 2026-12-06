# Record Episode 1 as Nora

## Make the first take
Extract the player download before opening it. The game is a desktop and mobile browser game. The recording desk is designed for a computer. Wear headphones. Start the desk with **Start-Studio-Windows.cmd** or `python3 start-studio.py`. The desk opens on a loopback address and serves only the extracted folder. Put recordings elsewhere.

1. **Set up Nora.** Choose the lifelike portrait. Start the mic, speak at a normal volume, and check that her mouth opens. Start the camera only if you want your movement to steer the puppet. Her generated portrait is the picture the audience sees. The illustrated option offers green-screen and transparent backdrops.
2. **Find your voice.** The mic first drives the face silently. Enable the booth's audio output to hear the effect. Start near your natural pitch; try +2 semitones and listen to the whole sentence. Use your own pace and reactions. High pitch alone loses the joke. A quiet “Wait. Did the hat get a vote?” works. With the game focused in the local desk, hold Alt+M to open Nora’s mouth manually. Alt+1, Alt+2 and Alt+3 change her reaction.
3. **Set your frame.** Use **Back to game**. Place Nora on the side with open space, or hide her to show evidence. **Clean view** hides the studio toolbar. Escape brings it back; the lower-left menu also works. For a first wide take, use a 1920×1080 canvas and a 16:9 browser viewport. Maximize the browser and crop browser chrome in your recorder. F11 usually gives a clean full-screen browser on Windows.
4. **Record one sound mix.** With free OBS Studio on Windows, add a Window Capture of the studio browser and enable its application audio. Mute the raw microphone input and duplicate desktop audio in OBS. A clap and one line confirm you hear a single changed voice in the saved recording and that the mouth timing is comfortable. The booth processes live audio; the recorder creates the video file.
5. **Play the first level.** Let chat see the empty purse. Try to pay the official and read the block. Pause over both choices. Record the refusal once for the joke, then take the LLC route. Follow the car meter and the clock. Before asking for more authority, say aloud what the new rule would change. On the loan beat, let both the starting debt and forgiven balance register. For the auditor episode, let the player see the buddy sign ahead. Count the first two delivered warnings aloud. Let the third dodge in silence. Then read the actual follow-up finding. Open one real document per explanation.
6. **Make the short after the master.** Mark the wide take at the blocked payment, first company, deadline, loan receipt and the third-warning dodge. Select **Vertical cut**, replay the same branch in portrait, and hold the same beats. Place the vertical gameplay under the selected audio from the wide take, or record a shorter reaction if the timing works better. The portrait scene gives the game and Nora separate space. A 1080×1920, 30 fps master is a practical working preset for a TikTok, YouTube Short or Facebook Reel. Watch it on a phone before publication. Leave time to read the conclusion.
7. **Perform it again in Spanish.** Choose the studio language before starting. EN and ES share choices and actions; the lengths of your spoken lines can differ. To reopen directly in Spanish, use `python3 start-studio.py --lang es`. Record each language separately.

**Use Nora as a webcam in another recording app.** Capture the standalone booth in OBS, choose that scene or source in Virtual Camera settings, and click **Start Virtual Camera**. Select **OBS Virtual Camera** in your recording app. For a local recording, OBS already records the booth’s processed audio. Another app needs its own audio input routing to receive that processed voice. [OBS Virtual Camera](https://obsproject.com/kb/virtual-camera-guide).

Original OBS guides: [OBS Studio](https://obsproject.com/) · [Window Capture](https://obsproject.com/kb/window-capture-sources) · [Application audio on Windows](https://obsproject.com/kb/application-audio-capture-guide).

## Cut the same live performance into a wide video and a short

Use **Edit master** before the take. It places clean gameplay in the left half and a 4:3 Nora feed in the center of the right half. Use **Clean view**; crop the source in OBS to that exact 32:9 stage. Set the recording canvas to 3840×1080, or 2560×720 for a smaller computer. If your physical monitor is 16:9 there will be space above and below the stage. Crop that space in OBS and fit the remaining strip to the recording canvas. Check both people and all buttons in the preview. On a small display the studio renders at the size of its browser window; enlarging the recording afterward cannot recover missing detail.

Keep the original recording. With Python 3 and FFmpeg installed, run the first command for the complete 16:9 master. Use the second for an excerpt from the very same take. Replace the example times with the offer and payoff from your recording; each time is measured in seconds. Existing outputs are preserved.

```sh
python cut-take.py episode01.mkv ep01-en-wide.mp4
python cut-take.py episode01.mkv ep01-en-short.mp4 --start 12 --duration 26 --vertical
```

The vertical export keeps the entire game image above Nora, with the same audio and facial reactions. If a receipt needs more space on a phone, use the responsive **Vertical cut** studio layout to record that shot as an insert. Use separate filenames for ES. En español, **Máster de edición** guarda juego y avatar lado a lado en una sola toma. Los mismos comandos generan el video completo y un clip vertical con tu reacción original.

## Opening lines

**EN.** “What's up, chat! Let's see what this game's about. Heard it's good!”

**ES.** “¡Qué tal, chat! A ver de qué trata este juego. ¡Dicen que está bueno!”

Leave space before clicking. For the optional Harbor Vote, when the hat lands, try “Hold up. Who's under the hat? Same person. And what's he buying? Still his vote. Yay! Governmenting is fun!” Or “Un momento. ¿Quién lleva el sombrero? La misma persona. ¿Y qué está comprando él? Su voto. ¡Qué divertido es gobernar!” Let the pause and your expression carry the joke.

## Grabar la partida

Empieza con una toma horizontal completa. Abre **Configurar a Nora**, ponte audífonos, enciende el micrófono y activa la salida de audio para escuchar la voz procesada. La cámara es opcional. En OBS, captura la ventana del estudio y su audio una sola vez. Silencia la entrada directa del micrófono. Graba diez segundos y escucha la prueba.

Lee en voz alta el mensaje que bloquea el pago. Haz una pausa antes de decidir. Deja que se vea el cambio en la cuenta del préstamo. Cuando se escape el botón del tercer aviso, abre el expediente real y distingue lo que prueba el documento de lo que todavía hay que averiguar. Para el clip vertical, repite la misma ruta con **Video vertical**. Así caben los documentos y Nora en el teléfono. Conserva la toma completa de cada idioma.

## Edit or hand off to a fresh session

- Record one desk or decision at a time. Choose its question, documented decision and payoff before starting the take.
- Start with the editable HTML in **source/**. The game owns both languages, story decisions, receipt logic and camera overlays. The booth owns Nora's expressions, voice settings and camera/mic permissions. The stream desk composes them. Keep new chapter facts in its game script; Nora stays in her streaming room.
- Keep the accepted **art/** WebP files byte-for-byte. The realistic performance portrait uses four matched frames. To revise her clothing or features, make a new version of the set and review it at inset size in both speaking and resting poses. A fresh text prompt alone cannot recreate an accepted face.
- Keep state, dialogue, and the bill/ballot/hat lettering editable. The campaign starts with no companies. One company unlocks sheriff, two unlock auditor, four unlock state senator and eight unlock governor. The U.S. Senate, presidency and Commerce follow. The Harbor Vote is an optional separate save. In that bonus scenario the refused offer stays on the record. On the other branch the company receives the payment and the elected person still controls the vote. The hat is the fictional visual joke. The real Louisiana case has its own people, decision and original documents.
- Follow **ART-DIRECTION.md** for frozen assets and their prompts. At the game project root run `python3 tools/build.py`. The extracted ZIP runs without an engine, network, external fonts or add-ons. Choose A and B in both languages; check the game in desktop and narrow phone windows, the booth with device permission denied, and the studio with sound off and on. Keep the public ZIP and editable sources together in the same reviewed change.
- Save your footage outside the release folder. Give takes a route and locale such as `ep01-B-en-wide-01`. Record the commit, file SHA, decision path, language, pitch, and any cuts for the take. Keep approved footage if two edits must match exactly.
