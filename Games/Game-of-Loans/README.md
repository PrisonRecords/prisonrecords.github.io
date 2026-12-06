# Game of Loans
*A Song of I.C.E. and Liars*

**Is It a Bribe or Is It a Business? · Playable campaign**  
*Nora discovers LLCs.*

## Play
Download [Game-of-Loans-Episode-01.zip](downloads/Game-of-Loans-Episode-01.zip?raw=1), extract the whole ZIP, and open **index.html** in a browser. Windows players can also double-click **Play-Windows.cmd** to launch a dedicated game window using an installed Edge browser. Choose **Español** for the Spanish game. All seven offices and their case summaries work offline. The buttons that open original public records use the internet.

Start with three coins outside city hall. Form a company to get your first badge. As sheriff, trace a work-release contract to the people who got paid. As auditor, catch a buddy signing ahead and try to make the third warning stick. Then vote, sign and file your way through the state Senate, governor’s office, U.S. Senate, presidency and Commerce. At each desk, your next power depends on what you finish.

**Jump straight to the auditor for review.** Open the game, choose **Load**, and select **checkpoints/auditor-en.json** from the extracted ZIP. For Spanish, load **checkpoints/auditor-es.json**. Both saves were exported by playing the campaign up through sheriff. Advancing from them continues the normal game.

The LLC counter measures progress in this fictional career. Named officials, dates, votes and dollar amounts appear on public-record cards. You can replay a choice or open its source.

The bonus case **The Harbor Vote** lets you physically slide an envelope, inspect a receipt and trace a documented bribery case in Slidell. You can also open **harbor.html** directly.

## Android
Download the signed [Game-of-Loans-Android.apk](downloads/Game-of-Loans-Android.apk?raw=1) on an Android phone. Open the APK and follow the system’s install prompt. It includes the offline game in both languages. The desktop recording booth is in the ZIP.

## Play as Nora
On a computer with Python 3, double-click **Start-Studio-Windows.cmd** on Windows, or run `python3 start-studio.py` on macOS or Linux. The launcher opens a private recording desk on your own computer. Leave the launcher open while you play. Select **Set up Nora** to choose inputs. Use headphones if you turn on the changed voice. Select **Back to game**, then **Clean view** for recording. Press Escape or use the lower-left menu to restore the controls. More recording notes and both opening lines are in **CREATOR.md**.

## Jugar
Descarga [Game-of-Loans-Episode-01.zip](downloads/Game-of-Loans-Episode-01.zip?raw=1), extrae todo el contenido y abre **index.html** en tu navegador. Elige **Español**. Empiezas sin poder y con tres monedas. Tu primera empresa te abre la oficina del alguacil. Sigue los pagos de un contrato. Luego, como auditor, intenta enviarle un tercer aviso a tu amigo. Vota en el Senado estatal, firma como gobernador, vota en el Senado federal y llega a la presidencia y a la Secretaría de Comercio. El contador de empresas mide tu avance en esta carrera ficticia. Las fichas identifican a las personas reales y enlazan a los documentos. Las siete oficinas funcionan sin conexión. Los enlaces a las fuentes sí necesitan internet.

Para grabarte como Nora, abre el iniciador de Windows o ejecuta `python3 start-studio.py --lang es`. Elige **Configurar a Nora**, prueba el micrófono con auriculares, vuelve al juego y pulsa **Solo escena**. La guía **CREATOR.md** incluye la preparación para grabar en español.

## Build from the repository
From this game's source folder, run `python3 tools/build.py`. Open **build/index.html** or distribute **downloads/Game-of-Loans-Episode-01.zip**. The extracted game runs in an installed browser. The playable route, case sources and instructions for editing it are in **CAMPAIGN.md**. Android packaging and signing are in **android/README.md**. Source art and the recording layout are included in the repository for future edits.
