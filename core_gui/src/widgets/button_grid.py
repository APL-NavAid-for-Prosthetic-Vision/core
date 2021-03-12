# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import sys 
import os
import numpy as np
from functools import partial
import string
from threading import Lock
import time

# custom modules
sys.path.insert(0, os.path.dirname(__file__))
from toggle_button import ToggleButton


################################################################################
# Grid of toggle buttons
################################################################################
class ButtonGrid(QWidget):
    def __init__(self, width, height, cols, rows):
        super().__init__()

        self.test_mutex = Lock()

        # Number of columns
        self.cols = cols
        # Number of rows
        self.rows = rows
        # Intensity
        self.intensity = 31
        # Current Grid State
        self.grid_state = np.zeros((self.rows, self.cols))

        # Recording
        self.currently_recording = False
        self.recording = []

        # Set width/height of grid
        self.setFixedSize(width, height)
        # Layout with no spacing/margins
        layout = QGridLayout()
        layout.setSpacing(0)  
        layout.setContentsMargins(0, 0, 0, 0)

        # Row labels
        row_labels = []
        for i in range(rows):
            row_labels.append(QPushButton(string.ascii_uppercase[i]))
            row_labels[i].setMinimumSize(QSize(int(width/cols), int(height/rows)))
            row_labels[i].setMaximumSize(QSize(int(width/cols), int(height/rows)))
            layout.addWidget(row_labels[i], i+1, 0)

        # Column labels
        col_labels = []
        for j in range(cols):
            col_labels.append(QPushButton(str(j)))
            col_labels[j].setMinimumSize(QSize(int(width/cols), int(height/rows)))
            col_labels[j].setMaximumSize(QSize(int(width/cols), int(height/rows)))
            layout.addWidget(col_labels[j], 0, j+1)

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
                self.buttons[(i, j)].setContextMenuPolicy(Qt.CustomContextMenu)
                self.buttons[(i, j)].customContextMenuRequested.connect(partial(self.buttonRightClicked, i, j))
                # add to the layout
                layout.addWidget(self.buttons[(i, j)], i+1, j+1)

        # Apply layout
        self.setLayout(layout)


    # Left click button, set intensity level
    def buttonClicked(self, i, j):

        grayscale = self.intensity * 8
        h = hex(grayscale)[2:]
        if len(h) < 2:
            h = '0' + h
        self.buttons[(i, j)].setStyleSheet("background-color : #" + h + h + h) 
        self.grid_state[i, j] = self.intensity   

        if (self.currently_recording):
            self.recording.append(self.state())


    # Right click button, clear intensity level
    def buttonRightClicked(self, i, j):

        self.buttons[(i, j)].setStyleSheet("background-color : black") 
        self.grid_state[i, j] = 0

        if (self.currently_recording):
            self.recording.append(self.state())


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


    def setIntensity(self, intensity):
        self.intensity = intensity


    def startRecord(self):
        self.currently_recording = True
        self.recording = []


    def stopRecord(self):
        self.currently_recording = False
        return self.recording