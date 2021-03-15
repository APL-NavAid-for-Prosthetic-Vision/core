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
from widgets.button_grid import ButtonGrid
from widgets.rotate_widget import RotateWidget
from groups.image_grid import ImageGrid
from groups.stim_cont import StimCont
from groups.frame_seq_cont import FrameSeqCont
from groups.frame_seq_win import FrameSeqWin
from groups.stim_vis import StimVis


################################################################################
# Main Core GUI
################################################################################
class CoreGUI(QWidget): 
    def __init__(self): 
        super().__init__() 

        # Image Grid
        self.img_grid = ImageGrid(self)

        # Stimulation Visualization
        self.stim_vis = StimVis(self)

        # Stimulation Control
        self.stim_cont = StimCont(self)

        # Frame Sequence Control
        self.seq_cont = FrameSeqCont(self)

        # Frame Sequence Window
        self.seq_win = FrameSeqWin(self)

        # set layout
        main_layout = QGridLayout()
        main_layout.addWidget(self.img_grid, 0, 0, 3, 1)
        main_layout.addWidget(self.stim_vis, 0, 1, 1, 1)
        main_layout.addWidget(self.stim_cont, 1, 1, 1, 1)
        main_layout.addWidget(self.seq_cont, 2, 1, 1, 1)
        main_layout.addWidget(self.seq_win, 0, 2, 3, 1)
        self.setLayout(main_layout)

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

        # Play sequence button was hit, output is a list
        if isinstance(self.manual_output_grid, list):
            grid = self.manual_output_grid

        # output mode is continuous
        elif self.stim_cont.getMode() == "Continuous":    
            grid = self.img_grid.getGrid()             
            if not self.stim_cont.getEnabled():
                grid[:, :] = 0

        # output mode is continuous
        elif self.stim_cont.getMode() == "Manual":
            grid = self.manual_output_grid
            if not self.stim_cont.getEnabled():
                grid[:, :] = 0

        return grid


    # Once app is done playing sequence, call this function in app
    def done_playing(self):
        self.manual_output_grid = np.zeros((6, 10))


# create pyqt5 app 
if __name__ == '__main__':

    # Q Application
    App = QApplication(sys.argv) 

    # create the instance of our Window 
    gui = CoreGUI() 

    # start the app 
    sys.exit(App.exec()) 
