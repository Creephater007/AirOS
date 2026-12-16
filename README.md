# AirOS
Gesture control for windows operating systems.

![Alt text for the image](favicon.ico)

### Requirements & Installation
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

### Modify yourself
You can modify the code easily to your needs by adding a method in `/src/computer_actions.py` and adding this in the `actions` dictionary the `execute`-method.

Then edit the `MENU_ITEMS` in `radial_menu` to execute your new action. You can also freely edit the menu label there.
