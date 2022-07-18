# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import math
import rospy


################################################################################
# Grid of toggle buttons
################################################################################
class HapticGrid(QWidget):

    def __init__(self, diag_size, rows, cols, functional_grid_indexes):
        """
        Params:
            diag_size   pixel size of widget
            rows        number of rows in haptic display grid
            cols        number of columns in haptic display grid
            functional_grid_indexes      dictionary of {functional_key: grid_idx} pairs for each tactor function (e.g. "left", "right", etc)
        """

        super().__init__()

        # grid definition
        self.cols = cols
        self.rows = rows
        button_size = diag_size / math.sqrt(cols**2 + rows**2)

        # validate functional grid indexes
        self.functional_grid_indexes = {}
        for key in functional_grid_indexes:
            grid_idx = functional_grid_indexes[key]
            if grid_idx[0] >= self.rows or grid_idx[1] >= self.cols:
                rospy.logerr(f"invalid grid index ({grid_idx[0]},{grid_idx[1]}) for {key} function with haptic grid size {rows}x{cols}, removing this function from haptic grid")
            else:
                self.functional_grid_indexes[key] = grid_idx

        # Set width/height of widget
        self.setFixedSize(button_size*cols, button_size*rows)

        # button colors
        #  background
        graylevel = 150
        h = hex(graylevel)[2:]
        if len(h) < 2:
            h = '0' + h
        self.style_unused = "background-color : #" + h + h + h
        #  inactive: dark gray
        graylevel = 50
        h = hex(graylevel)[2:]
        if len(h) < 2:
            h = '0' + h
        self.style_inactive = "background-color : #" + h + h + h
        #  active: green
        self.style_active = "background-color : green"

        # Layout with no spacing/margins
        layout = QGridLayout()
        layout.setSpacing(0)  
        layout.setContentsMargins(0, 0, 0, 0)

        # build grid
        self.buttons = {}
        for i in range(self.rows):
            for j in range(self.cols):
                # keep a reference to the buttons
                self.buttons[(i, j)] = QPushButton()
                self.buttons[(i, j)].setCheckable(False)
                self.buttons[(i, j)].setMinimumSize(QSize(button_size, button_size))                
                # self.buttons[(i, j)].setMaximumSize(QSize(button_size, button_size))
                self.buttons[(i, j)].setStyleSheet(self.style_unused)
                # add to the layout
                layout.addWidget(self.buttons[(i, j)], i, j)
        
        # apply styling to tactor grid positions
        for key in self.functional_grid_indexes:
            grid_idx = self.functional_grid_indexes[key]
            self.buttons[grid_idx].setStyleSheet(self.style_inactive)

        # apply layout
        self.setLayout(layout)


    def set_functional_tactor_states(self, functional_tactor_states):
        """
        Params:
            functional_tactor_states      dictionary of {functional_key: tactor_state} pairs for each tactor function (e.g. "left", "right", etc)
        """

        # update the state of each functional grid index
        for key in self.functional_grid_indexes:
            grid_idx = self.functional_grid_indexes[key]
            if key in functional_tactor_states:
                tactor_state = functional_tactor_states[key]
                if tactor_state > 0:
                    self.buttons[grid_idx].setStyleSheet(self.style_active)
                else:
                    self.buttons[grid_idx].setStyleSheet(self.style_inactive)
