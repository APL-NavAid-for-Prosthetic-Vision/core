# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import numpy as np
import math
import rospy


################################################################################
# Grid of toggle buttons
################################################################################
class HapticGrid(QWidget):

    def __init__(self, diag_size, rows, cols, actuator_grid_indexes):
        super().__init__()

        # grid definition
        self.cols = cols
        self.rows = rows
        button_size = diag_size / math.sqrt(cols**2 + rows**2)

        # validate actuator indexes
        self.actuator_grid_indexes = []
        for idx in actuator_grid_indexes:
            if idx[0] >= self.rows or idx[1] >= self.cols:
                rospy.logerr(f"invalid actuator grid index ({idx[0]},{idx[1]}) for grid size {rows}x{cols}, disabling this actuator from haptic grid")
                self.actuator_grid_indexes.append((-1,-1)) # disable
            else:
                self.actuator_grid_indexes.append(idx)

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
        
        # apply actuator grid positions
        for idx in self.actuator_grid_indexes:
            if idx[0] != -1:
                self.buttons[idx].setStyleSheet(self.style_inactive)

        # apply layout
        self.setLayout(layout)


    def set_actuator_states(self, actuator_states):

        for i, value in enumerate(actuator_states):
            grid_idx = self.actuator_grid_indexes[i]
            if grid_idx[0] >= 0:
                if value > 0:
                    self.buttons[grid_idx].setStyleSheet(self.style_active)
                else:
                    self.buttons[grid_idx].setStyleSheet(self.style_inactive)
