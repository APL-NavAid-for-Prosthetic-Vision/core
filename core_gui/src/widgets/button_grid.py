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
                self.buttons[(i, j)] = ToggleButton()
                self.buttons[(i, j)].setMinimumSize(QSize(int(width/cols), int(height/rows)))
                self.buttons[(i, j)].setMaximumSize(QSize(int(width/cols), int(height/rows)))
                self.buttons[(i, j)].clicked.connect(partial(self.buttonClicked, i, j))
                # add to the layout
                layout.addWidget(self.buttons[(i, j)], i, j)
        # Apply layout
        self.setLayout(layout)

    # On button click, add click location to history 
    def buttonClicked(self, i, j):
        self.click_history.append((i, j))

    # Return current state of grid
    def state(self):
        self.grid_state = np.zeros((self.rows, self.cols))
        for i in range(self.rows):
            for j in range(self.cols):
                self.grid_state[i, j] = self.buttons[(i, j)].isChecked()
        return self.grid_state
    
    # Return history of button clicks
    def history(self):
        return self.click_history