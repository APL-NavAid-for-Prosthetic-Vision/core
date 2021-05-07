# GUI HST

## Description
* Contains GUI code for human subject testing

## Set Up
* Note: this code has been tested on Ubuntu 18.04.  It is not guaranteed to work on any other OS (e.g. Mac / Windows)
* To set up python environment correctly, I recommend using Anaconda 3
    * https://www.anaconda.com/products/individual 
* Create conda environment
    * conda env create -f environment.yml

## Run GUI
* Activate conda environment
    * conda activate gui_hst
* Run gui
    * python gui_app.py

## Info
* There are five groups in the GUI
    * Image Grid: Displays frames and allows for frame modification
    * Stimulation Visualization: Displays grid stimulation
    * Stimulation Control: Toggels stimulation configuration
    * Frame Sequence Control: Modifies frame sequence
    * Frame Sequence Window: Displays frame sequence

## Usage
* Stimulation Control Optiona
    * Click the Manual/Continuous button in the stimulation control group to modify stimulation visualization mode
        * Manual mode: stimulation visualization only updates when Update button is hit
        * Continuous mode: stimulation visualization is updated at specified frequency
    * Click the Enabled/Disabled button to toggle stimulation visualization on/off
    * Click the Update button to update visualization (When in Manual mode with visualization Enabled)
    * Modify the Frequency output to adjust stimulation visualization frequency.
* Create frame
    * Select rotation of frame using spin box below image grid
    * Modify resolution width/height with text fields
    * Clear the image grid and update the resolution (if changed)
    * Set intensity that selected pixels will be set to (0-31 range)
    * Left click on pixel to set intensity to specified value
    * Right click on pixel to set pixel intensity to zero
* Add frame too sequence
    * Click the add button in the frame sequence control group
* Modify frame name
    * Click on frame in Frame Sequence Group
    * Change text in text box in the frame info group in the frame sequence window group 
    * Click on the "Change Name" button
* Delete frame
    * Click on frame in Frame Sequence Group
    * Click the delete button in the frame sequence control group
* Replace frame
    * Select frame in frame sequence window
        * This will modify displayed image grid in the image grid group and adjust the number next to the replace button
    * Modify frame in the image grid window (see "create frame")
    * Enter frame number to modify next to replace button in the frame sequence control window
    * Click the replace button
* Create dynamic frame sequence
    * Modify image grid to be desired first frame
    * Click start dynamic button in frame sequence control group
    * Modify image grid
        * Each modification will be saved as an individual frame
    * Click stop dynamic button
* Change name sequence name
    * Modify text in text box in frame sequence group
* Save frame sequence
    * Click save button in frame sequence control group
    * Name file, select save location, hit save
* Load frame sequence
    * Click load button in frame sequence control group
    * Select file, hit load
* Clear frame sequence
    * Click clear button in frame sequence control group
* Play frame sequence
    * Set desired frame frequencey in frequency text box in Stimulation Control group
    * Set initial frame in text box next to play button
    * Click play
    * Click pause to stop playback

## Loading frame sequences externally
* Frame sequences are saved and loaded using pickle, which serializes and de-serializes python objects.
    * https://docs.python.org/3/library/pickle.html#:~:text=%E2%80%9CPickling%E2%80%9D%20is%20the%20process%20whereby,back%20into%20an%20object%20hierarchy. 
* I've provided an example python script for loading in frame sequences into python: "load_frseq.py"
    * You can use this as a reference / starting point for loading frame sequence files into python 
    * Once loaded, you can use this data however you'd like (e.g. exporting to other file types)