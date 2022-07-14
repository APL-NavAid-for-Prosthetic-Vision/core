# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import sys 
import os
import numpy as np
import sip

# custom modules
from widget_base import WidgetBase
from widgets.haptic_grid import HapticGrid


################################################################################
# Group for creating image frames
################################################################################
class HapticMonitor(WidgetBase, QGroupBox):
    
    def __init__(self, parent):
        
        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Haptic Feedback")

        # Access to entire GUI
        self.gui = parent

        # Grid Diagonal Size
        self.grid_size = 200
        self.grid_rows = 3
        self.grid_cols = 5

        # Actuator indexes
        self.actuator_grid_indexes = [
            (1, 0),    # 0
            (1, 1),    # 1
            (1, 3),    # 2
            (1, 4),    # 3
            (0, 2),    # 4
            (2, 2),    # 5
            (-1, -1),  # 6 - unused
            (-1, -1)   # 7 - unused
        ]

        self.build_widget()


    def build_widget(self):

        # Haptic Grid
        self.haptic_grid = HapticGrid(self.grid_size, self.grid_rows, self.grid_cols, self.actuator_grid_indexes)

        # widget layout
        self.layout = QGridLayout()
        self.layout.addWidget(self.haptic_grid, 0, 0, 1, 1)
        self.setLayout(self.layout)


    def set_actuator_states(self, actuator_states):
        self.haptic_grid.set_actuator_states(actuator_states)