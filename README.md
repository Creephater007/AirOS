# AirOS
Gesture control for windows operating systems. (Linux support coming soon!)

![Alt text for the image](favicon.ico)

## Requirements & Installation
- A camera connected to your windows PC
- `Python3` installed on your system

```powershell
git clone "https://github.com/Creephater007/AirOS.git"        # Clone the reposiitory
cd AirOS
```

For running the first time, use [`Setup.bat`](https://github.com/Creephater007/AirOS/blob/main/Setup.bat). This will install the requirements and start the program. After the initial start, you can simply use [`Start.bat`](https://github.com/Creephater007/AirOS/blob/main/Start.bat), which will only run the python script directly.


To launch the program automatically on startup, simply run the [`AddStartup.bat`](https://github.com/Creephater007/AirOS/blob/main/AddStartup.bat) in the root folder of this repository. This will also add the program to the start menu

## Usage instructions
You can open the circular menu on your main monitor above other windows by holding up your flat hand. 

When holding up your index finger only and moving your hand, you can highlight an option. 

You can select the highlighted option by pinching your thumb and index finger together.


When you want to cancel and close the menu, hold up a fist.

### Head calibration

This program uses head tracking for activation. If it does not detect a face looking in the calibrated direction +/-30°, the menu will close and will only be able to open when you are looking in your screen direction again.

When first starting the program, you will get a camera window to set your initial head rotation (look in the middle of your monitor(s)). This will create a new JSON file in the `/src/` folder. If the calibration is wrong, you can redo this process through the tray icon menu at any time.

## Modify yourself
You can modify the code easily to your needs by adding a method in `/src/computer_actions.py` and adding this in the `actions` dictionary the `execute`-method.

Then edit the `MENU_ITEMS` in `radial_menu` to execute your new action. You can also freely edit the menu label there.

These changes will be present right after saving the file and restarting the program (also from start menu).


## Contribution
If you have anything to add, feel free to open a [PR](https://github.com/Creephater007/AirOS/compare), or create an [issue](https://github.com/Creephater007/AirOS/issues/new). I am thankful for anyone who is willing to sacrifice some of their time in order to help make open source code better!
