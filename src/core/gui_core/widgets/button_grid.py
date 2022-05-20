# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import numpy as np
from functools import partial
import math


################################################################################
# Grid of toggle buttons
################################################################################
class ButtonGrid(QWidget):

    def __init__(self, diag_size, cols, rows, grid_changed_callback=None):
        super().__init__()

        # callback for changes to grid made by user
        self.grid_changed_callback = grid_changed_callback

        # Number of columns
        self.cols = cols

        # Number of rows
        self.rows = rows

        # Button Size
        button_size = diag_size / math.sqrt(cols**2 + rows**2)

        # Intensity
        self.intensity = 31

        # Current Grid State
        self.grid_state = np.zeros((self.rows, self.cols))

        # Recording
        self.currently_recording = False
        self.recording = []

        # Set width/height of grid
        self.setFixedSize(button_size*cols, button_size*rows)

        # Layout with no spacing/margins
        layout = QGridLayout()
        layout.setSpacing(0)  
        layout.setContentsMargins(0, 0, 0, 0)

        # Row labels
        row_labels = []
        for i in range(rows):
            row_labels.append(QPushButton(self.rownum_string(i+1)))
            row_labels[i].setMinimumSize(QSize(button_size, button_size))
            row_labels[i].setMaximumSize(QSize(button_size, button_size))
            layout.addWidget(row_labels[i], i+1, 0)

        # Column labels
        col_labels = []
        for j in range(cols):
            col_labels.append(QPushButton(str(j+1)))
            col_labels[j].setMinimumSize(QSize(button_size, button_size))
            col_labels[j].setMinimumSize(QSize(button_size, button_size))
            layout.addWidget(col_labels[j], 0, j+1)

        # Toggle buttons with callbacks
        self.buttons = {}
        for i in range(rows):
            for j in range(cols):
                # keep a reference to the buttons
                self.buttons[(i, j)] = QPushButton()
                self.buttons[(i, j)].setCheckable(True) 
                self.buttons[(i, j)].setStyleSheet("background-color : black") 
                self.buttons[(i, j)].setMinimumSize(QSize(button_size, button_size))
                # self.buttons[(i, j)].setMinimumSize(QSize(button_size, button_size))
                self.buttons[(i, j)].clicked.connect(partial(self.buttonClicked, i, j))
                self.buttons[(i, j)].setContextMenuPolicy(Qt.CustomContextMenu)
                self.buttons[(i, j)].customContextMenuRequested.connect(partial(self.buttonRightClicked, i, j))
                # add to the layout
                layout.addWidget(self.buttons[(i, j)], i+1, j+1)

        # Apply layout
        self.setLayout(layout)


    ### Button callbacks
    # Left click button, set intensity level
    def buttonClicked(self, i, j):

        # if recording, clear_grid
        if (self.currently_recording):
            for x in range(self.rows):
                for y in range(self.cols):
                    self.buttons[(x, y)].setStyleSheet("background-color : black") 
            self.grid_state[:, :] = 0

        # convert to grayscale
        grayscale = self.intensity * 8

        # set button color
        h = hex(grayscale)[2:]
        if len(h) < 2:
            h = '0' + h
        self.buttons[(i, j)].setStyleSheet("background-color : #" + h + h + h) 

        # set grid state
        self.grid_state[i, j] = self.intensity   

        # if recording, save state
        if (self.currently_recording):
            self.recording.append(self.getState())

        # grid changed callback
        if self.grid_changed_callback:
            print("ButtonGrid::buttonClicked()")
            self.grid_changed_callback()


    # Right click button, clear intensity level
    def buttonRightClicked(self, i, j):

        # set button color
        self.buttons[(i, j)].setStyleSheet("background-color : black") 

        # set grid state
        self.grid_state[i, j] = 0

        # if recording, save state
        if (self.currently_recording):
            self.recording.append(self.getState())

        # grid changed callback
        if self.grid_changed_callback:
            self.grid_changed_callback()


    ### Getter functions
    # Return current state of grid
    def getState(self):
        return np.copy(self.grid_state)


    ### Setter functions
    # Set current state of grid
    def setState(self, state):

        # copy state
        self.grid_state = np.copy(state)

        # For each row and column
        for i in range(self.rows):
            for j in range(self.cols):

                if state[i, j] != 0:
                    
                    # convert to grayscale
                    intensity = state[i, j]
                    grayscale = int(intensity * 8)

                    # set button color
                    h = hex(grayscale)[2:]
                    if len(h) < 2:
                        h = '0' + h
                    self.buttons[(i, j)].setStyleSheet("background-color : #" + h + h + h) 
                    self.buttons[(i, j)].setChecked(True)

                else:
                    # set button color
                    self.buttons[(i, j)].setStyleSheet("background-color : black") 
                    self.buttons[(i, j)].setChecked(False)

    # Set intensity
    def setIntensity(self, intensity):
        self.intensity = intensity


    ### Helper functions
    # Start recording
    def startRecord(self):
        self.currently_recording = True
        self.recording = []


    # Stop recording
    def stopRecord(self):
        self.currently_recording = False
        return self.recording


    # Generate row label string
    def rownum_string(self, n):
        string = ""
        while n > 0:
            n, remainder = divmod(n - 1, 26)
            string = chr(65 + remainder) + string
        return string