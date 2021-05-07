# GUI HST


## Description

This README describes the GUI code for human subject testing.


## Set Up

**Note**: this code has been tested on Ubuntu 18.04.  It is not guaranteed to work on any other OS (e.g. Mac / Windows)

### Installing Anaconda

An easy way to setup the python environment correctly is to use Anaconda 3. Other python environments besides Anaconda may be used, but may require additional setup to install all the python packages needed.
* Download Anaconda 3 from [here](https://www.anaconda.com/products/individual)

From the download options, select the 64-bit (x86) installer For Linux, which will download an .sh file to your computer. After downloading this file, you need to modify the file permissions to make the file executable.
* In this example, the downloaded file is `Anaconda3-2020.11-Linux-x86_64.sh` and the folder where it is saved is `~/Downloads`.

Open a terminal and enter the following series of commands to install Anadacond:

```bash
# open the folder for the downloaded file
cd ~/Downloads

# make file permissions executable
chmod +x ./Anaconda3-2020.11-Linux-x86_64.sh

# run Anaconda installer
./Anaconda3-2020.11-Linux-x86_64.sh
```

Install Anaconda to the default installation directory (which will install `anaconda3` to your home directory) and select the option to run `conda init` at the end of the install.

Now close your terminal and open a new terminal. You should see the word `(base)` on the first line of the terminal, which means that the conda base environment has been activated.

If you do not want conda to automatically activate its base environment every time you open a new terminal, set the auto_activate_base parameter to false:

```bash
# [optional] disable auto activate of conda base environment
conda config --set auto_activate_base false
```

### Creating Conda Environment

Now that Anaconda is installed you can create a new conda environment to run the GUI program. Open a terminal and goto the directory containing the GUI HST source code (the same folder that contains this README). We will use the `conda_environment.yml` file stored there to define the configuration for our conda environment:

```bash
# goto gui_hst directory
cd <path_to_gui_hst>

# create conda environment
conda env create -f conda_environment.yml
```


## Run GUI

Now we can run the GUI program. First activate the conda environment:

```bash
conda activate gui_hst
```

The word `(base)` on the first line of your terminal should change to `(gui_hst)` indicating that the conda environment for gui_hst is now loaded.

Now run the gui:

```bash
python gui_app.py
```

Note that as before, this command must be run from within the `gui_hst` folder.


## GUI Description

There are five sections to the GUI
* Image Grid: Displays frames and allows for frame modification
* Stimulation Visualization: Displays grid stimulation
* Stimulation Control: Toggels stimulation configuration
* Frame Sequence Control: Modifies frame sequence
* Frame Sequence Window: Displays frame sequence


## Using the GUI

Stimulation Control Options
  * Click the Manual/Continuous button in the stimulation control group to modify stimulation visualization mode
      * Manual mode: stimulation visualization only updates when Update button is hit
      * Continuous mode: stimulation visualization is updated at specified frequency
  * Click the Enabled/Disabled button to toggle stimulation visualization on/off
  * Click the Update button to update visualization (When in Manual mode with visualization Enabled)
  * Modify the Frequency output to adjust stimulation visualization frequency.


Editing the Current Frame
  * Select rotation of frame using spin box below image grid
  * Modify resolution width/height with text fields
  * Clear the image grid and update the resolution (if changed)
  * Set intensity that selected pixels will be set to (0-31 range)
  * Left click on pixel to set intensity to specified value
  * Right click on pixel to set pixel intensity to zero
 

Frame Sequence Controls

Add frame to sequence
  * Click the add button in the frame sequence control group
Delete frame from sequence
  * Click on frame in Frame Sequence Group
  * Click the delete button in the frame sequence control group
Replace frame in sequence
  * Select frame in frame sequence window
      * This will modify displayed image grid in the image grid group and adjust the number next to the replace button
  * Modify frame in the image grid window (see "create frame")
  * Enter frame number to modify next to replace button in the frame sequence control window
  * Click the replace button

Create dynamic frame sequence
(Creates a sequence of frames showing the pixels added one at a time)
  * Modify image grid to be desired first frame
  * Click start dynamic button in frame sequence control group
  * Modify image grid
      * Each modification will be saved as an individual frame
  * Click stop dynamic button

Change sequence name
  * Modify text in text box in frame sequence group
Save frame sequence
  * Click save button in frame sequence control group
  * Name file, select save location, hit save
Load frame sequence
  * Click load button in frame sequence control group
  * Select file, hit load
Clear frame sequence
  * Click clear button in frame sequence control group

Play frame sequence
  * Set desired frame frequencey in frequency text box in Stimulation Control group
  * Set initial frame in text box next to play button
  * Click play
  * Click pause to stop playback


## Using Saved Frame Sequences Outside the GUI

The GUI saves and loads frame sequences using pickle, which serializes and de-serializes python objects.
* Description of pickel [here](https://docs.python.org/3/library/pickle.html#:~:text=%E2%80%9CPickling%E2%80%9D%20is%20the%20process%20whereby,back%20into%20an%20object%20hierarchy)


To load saved frames for use outside the GUI environment, the following example python script is provided for loading frame sequences in python: `load_frseq.py`
* You may use this script as a reference / starting point for loading frame sequence files into Python using your own code.
* Once loaded, you can use this data however you'd like (e.g. exporting to other file types)
