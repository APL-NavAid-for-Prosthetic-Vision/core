#!/usr/bin/env python

# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# Python Imports
import sys
import os
import threading
import numpy as np
import time

# Custom Imports
sys.path.insert(0, os.path.dirname(__file__) + "/..")
from gui import CoreGUI


################################################################################
# Non-ROS App behind GUI
################################################################################
class GUI:


    # Initializer
    def __init__(self):

        # Q Application
        App = QApplication(sys.argv) 

        # create the instance of our Window 
        self.gui = CoreGUI() 

        # Launch thread
        stop_thread = False
        t = threading.Thread(target=self.thread, args =(lambda : stop_thread, ))
        t.daemon = True
        t.start()

        # start the app 
        App.exec()

        # End thread
        stop_thread = True
        t.join()


    def thread(self, stop):

        # Set initial rate
        r = 1.0 / 20.0

        # Loop
        while True:

            # Update frequency
            r = 1.0 / 20.0

            ### Output grid
            grid = self.gui.getGrid()
            # If the grid is a list
            if isinstance(grid, list):
                # Publish set each element
                for element in grid:
                    output = element["frame_grid"] * 8
                    self.gui.stim_vis.setImg(output)  
                    time.sleep(r)
                self.gui.done_playing()
            # Otherwise, set grid 
            else:
                grid = np.copy(grid * 8)              
                self.gui.stim_vis.setImg(grid)        

            # Sleep
            time.sleep(r)

            # End loop if stop function is called
            if stop(): 
                break
        



# Main function
if __name__ == '__main__':
    try:
        gui = GUI()
    except rospy.ROSInterruptException:
        pass