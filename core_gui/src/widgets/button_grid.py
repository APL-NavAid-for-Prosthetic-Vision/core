from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *
import sys 
import os
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from toggle_button import ToggleButton


class ButtonGrid(QWidget):
    def __init__(self, width, height, cols, rows):
        super().__init__()

        self.cols = cols
        self.rows = rows

        self.setFixedSize(width, height)
        layout = QGridLayout()
        layout.setSpacing(0)  # No Spacing
        layout.setContentsMargins(0, 0, 0, 0)
        self.buttons = {}
        for i in range(rows):
            for j in range(cols):
                # keep a reference to the buttons
                self.buttons[(i, j)] = ToggleButton()
                self.buttons[(i, j)].setMinimumSize(QSize(int(width/cols), int(height/rows)))
                self.buttons[(i, j)].setMaximumSize(QSize(int(width/cols), int(height/rows)))
                # add to the layout
                layout.addWidget(self.buttons[(i, j)], i, j)
        self.setLayout(layout)
    
    def state(self):
        self.grid_state = np.zeros((self.rows, self.cols))
        for i in range(self.rows):
            for j in range(self.cols):
                self.grid_state[i, j] = self.buttons[(i, j)].isChecked()
        return self.grid_state