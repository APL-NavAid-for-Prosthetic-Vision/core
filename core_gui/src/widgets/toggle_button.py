# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import sys 

################################################################################
# Simple toggle button.  Black when pressed, white when unpressed
################################################################################
class ToggleButton(QPushButton):
    def __init__(self):
        super().__init__()

        # setting checkable to true 
        self.setCheckable(True) 

        # setting calling method by button 
        self.clicked.connect(self.changeColor) 

    # method called by button 
    def changeColor(self): 

        # if button is checked 
        if self.isChecked(): 
            # setting background color to light-blue 
            self.setStyleSheet("background-color : black") 
        # if it is unchecked 
        else: 
            # set background color back to light-grey 
            self.setStyleSheet("background-color : white") 