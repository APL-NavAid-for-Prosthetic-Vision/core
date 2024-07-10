# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

import rospy
from std_msgs.msg import Empty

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
        self.function_to_grid_index = {
            "far_left": (1,0),
            "left": (1,1),
            "right": (1,3),
            "far_right": (1,4),
            "forward": (1,2),
            "up": (0,2),
            "down": (2,2)
        }

        # tactor indexes for each tactor function
        # initialize to some value for now; it will be reconfigured later
        self.function_to_tactor_index = {
            "far_left": 0,
            "left": 1,
            "right": 2,
            "far_right": 3,
            "forward": 4,
            "up": 5,
            # reserved: 6
            "down": 7
        }

        self.build_widget()

        # ROS Subscribers
        rospy.Subscriber("/haptic_device/haptic_fault", Empty, self.haptic_fault_callback, queue_size=1)


    def build_widget(self):

        # Haptic Grid
        self.haptic_grid = HapticGrid(self.grid_size, self.grid_rows, self.grid_cols, self.function_to_grid_index)

        # widget layout
        self.layout = QGridLayout()
        self.layout.addWidget(self.haptic_grid, 0, 0, 1, 1)
        self.setLayout(self.layout)


    def set_function_to_tactor_indexes(self, function_to_tactor_index):
        """
        Params
            function_to_tactor_index:  {functional_key: tactor_index} dictionary
        """
        self.function_to_tactor_index = function_to_tactor_index


    def set_tactor_index_states(self, tactor_states):
        """
        Params
            tactor_states:  8-element array of tactor states ordered by tactor index
        """

        functional_tactor_states = {}
        for key, tactor_index in self.function_to_tactor_index.items():
            functional_tactor_states[key] = tactor_states[tactor_index]
        self.haptic_grid.set_functional_tactor_states(functional_tactor_states)


    def haptic_fault_callback(self, msg: Empty):
        self.haptic_grid.set_fault_state(True)
