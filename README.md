# VALORANT Instalocker
A VALORANT Instalocker with a clean GUI

> This fork keeps the agent list current (through **Hush**), adds a settings menu for continuous instalocking, and fixes bugs from the original project.
-------------------------------
![image](https://github.com/SuppliedOrange/VALORANT-Instalocker/assets/70258998/000c238b-c72e-4682-abc6-90fca7d2cbda)

<br>

![GitHub Downloads (all assets, all releases)](https://img.shields.io/github/downloads/SuppliedOrange/VALORANT-Instalocker/total?style=flat-square&label=Total%20Downloads&color=brown)
![GitHub Downloads (all assets, latest release)](https://img.shields.io/github/downloads/SuppliedOrange/VALORANT-Instalocker/latest/total?style=flat-square&label=People%20using%20the%20latest%20release&color=brown)

## 🎡 Features

- Select an agent, hop into a game and it instalocks before you even know it!
- Includes every agent up through **Hush** (Duelist, released October 27, 2026)
- **Settings menu** (gear button next to the search bar, or the mode pill in the top-right) to switch between **Once** (stops after locking one game) and **Continuous** (keeps locking every game until you click **STOP** or close the app), saved across restarts
- Works separately from the game through the VALORANT API using [valclient](https://github.com/colinhartigan/valclient.py)
- Allows you to stop the application from waiting for pre-game whenever
- Allows you to switch between characters while instalocking
- Stops instalocking and sending API requests as soon as an error is found
- Clean and straightforward UI
- Fixed 3 second refresh limit to better prevent API abuse
- Agent banners, agent previews and other stuff i put in because memes

<br>

## 📩 Installation
[Link]: https://github.com/SuppliedOrange/VALORANT-Instalocker/releases/latest 'Latest Release'
[Button Icon]: https://img.shields.io/badge/Releases-EF2D5E?style=for-the-badge&logoColor=white&logo=DocuSign
[![Button Icon]][Link]


<br>

## ❔ How to use

- Start VALORANT and this app.
- (Optional) Click the gear button next to the search bar (or the mode pill in the top-right) to choose **Once** or **Continuous** instalock mode. Your choice is saved to `%LOCALAPPDATA%\VALORANT Instalocker\settings.json`.
- Select any agent from the left-hand-side.
- Instalocking should begin automatically, that's it!
- Optionally, it's recommended to have [Google Chrome](https://www.google.com/intl/en_in/chrome/) installed. The .exe will simply open in your default browser otherwise, but it will still work.

<br>

## ❌ Windows protected your PC
The application might refuse to run because Windows will assume this is malicious.
<br>
The fix is pretty simple, click on `More Info` and click on `Run Anyway`
<br>
Is that safe? Yes, it is. Windows protects your PC because this is an unsigned executable from an external source. If you're feeling a little paranoid, you can build it yourself with the instructions below!

<br>

## ❓ Can I get banned?
Instalocking is a bannable offense. You likely won't get banned unless you go around telling everyone you have an instalocker. I wouldn't recommend keeping it running for long periods of time because it sends API requests instead of listening to the websocket. This is a very small project for educational purposes so I won't provide features like failsafes, that is up to you. Even if Riot detects this (through .exe blacklisting or pregame request measurement), you will likely only recieve a 7 day ban for API abuse. That's still unlikely to occur and hasn't happened yet.

> [@deadly](https://github.com/deadly): With all programs like this, there is no guarantee that it's safe because using the VALORANT API in this manner is against Riot's Terms of Service. However, this program does not use an autoclicker to select the agent, read the game's memory, or change the game's files; therefore, the anticheat shouldn't be triggered. No suspensions have been reported so far from using this method of exploit.

<br>

## 🛠 Building

- For your convenience, run `install.bat` and then `build.bat`. The executable will be placed in `./dist`.
- Manual setup on Windows:
    - `python -m pip install -r requirements.txt`
    - `python main.py` to run from source
    - `python install_and_build/build.py` to build a one-file executable with PyInstaller (bundles `web/` and Eel's `eel.js`)

<br>

## Adding agents

- Add the agent name and UUID to `./web/json/agents.json`. It is the single source of truth: the UI builds its list from it and `main.py` loads and validates the same file at startup. The order in this file controls the agent order in the UI.

- Add an agent banner in `./web/assets/images/agent-banners`. The file name must be the agent's name in *lower case* and the file should be a real PNG. <br>
  The css that crops the banner is as follows. Crop the banner image and adjust it accordingly:
  ```css
  .agent-thumb {
    max-width: 40vw;
    height: 7vw;
    object-fit: cover;
    object-position: 0vw -6vw;
    position: absolute;
    z-index: -1;
    aspect-ratio: 20 / 3;
    transform: skewY(5deg);
    transition: transform 0.2s;
  }
  ```

- Add an agent preview in `./web/assets/images/agent-previews`. The file name must be the agent's name in *lower case* with a `-preview.gif` suffix and the file should be a real GIF.

<br>

## 🤷‍♀️ Support / Feedback:

- You can hit me up on Discord [@lternatively](https://discord.com/users/735322421862727760)

- For most issues, use the `--debug` parameter to log everything that happens when you try to instalock then make an issue on github:
  [Method 1](https://i.imgur.com/InEbwdz.mp4) [Method 2](https://i.imgur.com/R5ElrrP.png) <br>
  The log is written to `valorant_instalocker.log` in the folder the app was started from (or your temp folder if that folder isn't writable).
  
- Sometimes the instalocker waits for a few seconds after the loading screen to instalock, this is because it scans for the pre-game screen every 3 seconds. You can change the loop delay in the code for yourself.

#### Notes
+ I am not responsible for **misuse** of this application, I do not condone using this and this only exists as an educational resource.

<br>

## 📰 Credits

- Heavily inspired by [valorant-agent-yoinker](https://github.com/deadly/valorant-agent-yoinker) that uses [valclient](https://github.com/colinhartigan/valclient.py)
- All agent banners with the black background art style were made by [ExCharny](https://www.deviantart.com/excharny)
- Clove Banner by [slynxoxo](https://twitter.com/slynxoxo/) from [this post](https://twitter.com/slynxoxo/status/1771862541850861971)
- Most Agent previews (sprays and official stickers) are from the official [VALORANT giphy page](https://giphy.com/playvalorant)
- Hush banner and preview use official Riot Games VALORANT assets from [playvalorant.com](https://playvalorant.com/en-us/agents/hush/)
- [munibug](https://www.twitch.tv/munibug) gif by [@walfieee](https://twitter.com/walfieee)
- Application Icon and Favicon by [u/Odeuo](https://www.reddit.com/user/Odeuo/)
- Some of the agent previews and banners come from unknown sources, let me know if you find their sources!

## Legal
This is not affiliated with Riot Games.
If you are a representative of Riot and wish to have this repository taken down, please reach out to me on my email from an official mailing address.
