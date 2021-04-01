# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import sys 
import os
import numpy as np


################################################################################
# System GUI
################################################################################
class SystemGUI(QWidget): 
    def __init__(self): 
        super().__init__() 

        # window pixel offsets and size
        self.x_offset_label = QLabel("X Offset")
        self.y_offset_label = QLabel("Y Offset")
        self.width_label = QLabel("Width")
        self.height_label = QLabel("Height")
        self.x_offset = QSpinBox(minimum=0, maximum=720)
        self.y_offset = QSpinBox(minimum=0, maximum=576)
        self.width = QSpinBox(minimum=1, maximum=720)
        self.height = QSpinBox(minimum=1, maximum=576)

        # layout
        main_layout = QGridLayout()
        main_layout.addWidget(self.x_offset_label, 0, 0, 1, 1)
        main_layout.addWidget(self.y_offset_label, 1, 0, 1, 1)
        main_layout.addWidget(self.width_label, 2, 0, 1, 1)
        main_layout.addWidget(self.height_label, 3, 0, 1, 1)
        main_layout.addWidget(self.x_offset, 0, 1, 1, 1)
        main_layout.addWidget(self.y_offset, 1, 1, 1, 1)
        main_layout.addWidget(self.width, 2, 1, 1, 1)
        main_layout.addWidget(self.height, 3, 1, 1, 1)
        self.setLayout(main_layout)

        # show all the widgets 
        self.update() 
        self.show()

    def getXoff(self): return self.x_offset.value()
    def getYoff(self): return self.y_offset.value()
    def getWidth(self): return self.width.value()
    def getHeight(self): return self.height.value()

# create pyqt5 app 
if __name__ == '__main__':

    # Q Application
    App = QApplication(sys.argv) 

    # create the instance of our Window 
    gui = SystemGUI() 

    # start the app 
    sys.exit(App.exec()) 
