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
        self.img_grid = ImageGrid()

        # Stimulation Visualization
        self.stim_vis = StimVis()

        # Stimulation Control
        self.stim_cont = StimCont()

        # Frame Sequence Control
        self.seq_cont = FrameSeqCont(self)

        # Frame Sequence Window
        self.seq_win = FrameSeqWin(self)

        # # create a button
        # self.button = QPushButton("print")
        # self.button.clicked.connect(self.print_button) 

        # set layout
        main_layout = QGridLayout()
        main_layout.addWidget(self.img_grid, 0, 0, 3, 1)
        main_layout.addWidget(self.stim_vis, 0, 1, 1, 1)
        main_layout.addWidget(self.stim_cont, 1, 1, 1, 1)
        main_layout.addWidget(self.seq_cont, 2, 1, 1, 1)
        main_layout.addWidget(self.seq_win, 0, 2, 3, 1)
        # main_layout.addWidget(self.button, 2, 0)
        self.setLayout(main_layout)

        # show all the widgets 
        self.update() 
        self.show() 


# create pyqt5 app 
if __name__ == '__main__':

    # Q Application
    App = QApplication(sys.argv) 

    # create the instance of our Window 
    gui = CoreGUI() 

    # start the app 
    sys.exit(App.exec()) 
