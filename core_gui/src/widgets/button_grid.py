# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import sys 
import os
import numpy as np
from functools import partial

# custom modules
sys.path.insert(0, os.path.dirname(__file__))
from toggle_button import ToggleButton


################################################################################
# Grid of toggle buttons
################################################################################
class ButtonGrid(QWidget):
    def __init__(self, width, height, cols, rows):
        super().__init__()

        # Number of columns
        self.cols = cols
        # Number of rows
        self.rows = rows
        # History of button clicks
        self.click_history = []
        # Intensity
        self.intensity = 31
        # Current Grid State
        self.grid_state = np.zeros((self.rows, self.cols))

        # Set width/height of grid
        self.setFixedSize(width, height)
        # Layout with no spacing/margins
        layout = QGridLayout()
        layout.setSpacing(0)  
        layout.setContentsMargins(0, 0, 0, 0)
        # Toggle buttons with callbacks
        self.buttons = {}
        for i in range(rows):
            for j in range(cols):
                # keep a reference to the buttons
                self.buttons[(i, j)] = QPushButton()
                self.buttons[(i, j)].setCheckable(True) 
                self.buttons[(i, j)].setStyleSheet("background-color : black") 
                self.buttons[(i, j)].setMinimumSize(QSize(int(width/cols), int(height/rows)))
                self.buttons[(i, j)].setMaximumSize(QSize(int(width/cols), int(height/rows)))
                self.buttons[(i, j)].clicked.connect(partial(self.buttonClicked, i, j))
                # add to the layout
                layout.addWidget(self.buttons[(i, j)], i, j)
        # Apply layout
        self.setLayout(layout)

    # On button click, add click location to history 
    def buttonClicked(self, i, j):
        self.click_history.append((i, j, self.intensity))

        # if button is checked 
        if self.buttons[(i, j)].isChecked(): 
            # setting background color to light-blue 
            grayscale = self.intensity * 8
            h = hex(grayscale)[2:]
            if len(h) < 2:
                h = '0' + h
            self.buttons[(i, j)].setStyleSheet("background-color : #" + h + h + h) 
            self.grid_state[i, j] = self.intensity
        # if it is unchecked 
        else: 
            # set background color back to light-grey 
            self.buttons[(i, j)].setStyleSheet("background-color : black") 
            self.grid_state[i, j] = 0

    # Return current state of grid
    def state(self):
        return np.copy(self.grid_state)

    # Set current state of grid
    def setState(self, state):
        self.grid_state = np.copy(state)

        for i in range(self.rows):
            for j in range(self.cols):
                if state[i, j] != 0:
                    intensity = state[i, j]
                    grayscale = int(intensity * 8)
                    h = hex(grayscale)[2:]
                    if len(h) < 2:
                        h = '0' + h
                    self.buttons[(i, j)].setStyleSheet("background-color : #" + h + h + h) 
                    self.buttons[(i, j)].setChecked(True)
                else:
                    self.buttons[(i, j)].setStyleSheet("background-color : black") 
                    self.buttons[(i, j)].setChecked(False)


    
    # Return history of button clicks
    def history(self):
        return self.click_history

    def setIntensity(self, intensity):
        self.intensity = intensity