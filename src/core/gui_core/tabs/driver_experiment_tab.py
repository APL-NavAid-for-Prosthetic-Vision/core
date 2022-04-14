# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import sys 
import os
import numpy as np

# custom modules
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, '../' + os.path.dirname(__file__))
from widgets.button_grid import ButtonGrid
from widgets.rotate_widget import RotateWidget
from groups.image_grid import ImageGrid
from groups.stim_cont import StimCont
from groups.frame_seq_cont import FrameSeqCont

from groups.stim_vis import StimVis
from groups.landmark_selector_win import LandmarkSelectorWindow
from groups.goal_settings import GoalSettings
from groups.camera_view import CameraView


################################################################################
# Main Core GUI
################################################################################

class DriverExperimentTab(QWidget): 
    def __init__(self, window): 
        super().__init__() 

        self.gui_window = window
        # Image Grid
        self.img_grid = ImageGrid(self)

        # Camera View
        self.camera_view = CameraView(self)

        # Stimulation Visualization
        self.stim_vis = StimVis(self)

        # Stimulation Control
        self.stim_cont = StimCont(self)

        # Goal Settings
        self.goal_settings = GoalSettings(self)

        # # Frame Sequence Control
        # self.seq_cont = FrameSeqCont(self)

        # Frame Sequence Window
        self.landmark_win = LandmarkSelectorWindow(self)

        # set layout
        main_layout = QGridLayout()
        main_layout.addWidget(self.camera_view, 0, 0, 1, 1)
        main_layout.addWidget(self.img_grid, 1, 0, 2, 1)
        main_layout.addWidget(self.stim_vis, 0, 1, 1, 1)
        main_layout.addWidget(self.stim_cont, 1, 1, 1, 1)
        main_layout.addWidget(self.goal_settings, 2, 1, 1, 1)
        # main_layout.addWidget(self.seq_cont, 2, 1, 1, 1)
        main_layout.addWidget(self.landmark_win, 0, 2, 3, 1)
        self.setLayout(main_layout)

        self.img_grid.resize(10, 10)
        # show all the widgets 
        self.update() 
        self.show() 

        # Grid
        self.manual_output_grid = self.img_grid.getGrid()


    ### Getter functions
    # get grid width
    def getWidth(self): return np.shape(self.img_grid.getGrid())[1]

    # get grid height
    def getHeight(self): return np.shape(self.img_grid.getGrid())[0]

    # get grid rotation
    def getRotation(self): return self.img_grid.rotated_grid.rotation

    # get output grid
    def getGrid(self):


        # output mode is continuous
        if self.stim_cont.getMode() == "Continuous":    
            grid = self.img_grid.getGrid()             
            if not self.stim_cont.getOverride():
                grid[:, :] = 0

        # output mode is continuous
        elif self.stim_cont.getMode() == "Manual":
            grid = self.manual_output_grid
            if not self.stim_cont.getOverride():
                grid[:, :] = 0

        return grid

    # Once app is done playing sequence, call this function in app
    # def confirmGotGrid(self):
    #     if self.seq_cont.playbackPlaying():
    #         count = self.seq_cont.getPlaybackCount()
    #         count += 1
    #         if count > len(self.seq_win.frame_sequence):
    #             count = 1
    #             self.seq_cont.play_button.click()
    #         self.seq_cont.setPlaybackCount(count)
    def handle_settings_response(self, settings_response):
        pass


# create pyqt5 app 
if __name__ == '__main__':

    # Q Application
    App = QApplication(sys.argv) 

    # create the instance of our Window 
    #gui = DriverExperimentsTab() 
    gui = DriverExperimentTab()
    # start the app 
    sys.exit(App.exec()) 
