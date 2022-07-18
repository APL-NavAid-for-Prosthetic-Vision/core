# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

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

        # grid indexes for each tactor function
        self.functional_grid_indexes = {
            "far_left": (1,0),
            "left": (1,1),
            "right": (1,3),
            "far_right": (1,4),
            "up": (0,2),
            "down": (2,2)
        }

        # tactor indexes for each tactor function
        # initialize to some value for now; it will be reconfigured later
        self.functional_tactor_indexes = {
            "far_left": 0,
            "left": 1,
            "right": 2,
            "far_right": 3,
            "up": 4,
            "down": 5
        }

        self.build_widget()


    def build_widget(self):

        # Haptic Grid
        self.haptic_grid = HapticGrid(self.grid_size, self.grid_rows, self.grid_cols, self.functional_grid_indexes)

        # widget layout
        self.layout = QGridLayout()
        self.layout.addWidget(self.haptic_grid, 0, 0, 1, 1)
        self.setLayout(self.layout)


    def set_functional_tactor_indexes(self, functional_tactor_indexes):
        """
        Params
            functional_tactor_indexes:  {functional_key: tactor_index} dictionary
        """
        self.functional_tactor_indexes = functional_tactor_indexes


    def set_tactor_states(self, tactor_states):
        """
        Params
            tactor_states:  8-element array of tactor states ordered by tactor index
        """
        functional_tactor_states = {}
        for i, dict_el in enumerate(self.functional_tactor_indexes):
            key, tactor_index = dict_el
            functional_tactor_states[key] = tactor_states[tactor_index]
        self.haptic_grid.set_functional_tactor_states(functional_tactor_states)
