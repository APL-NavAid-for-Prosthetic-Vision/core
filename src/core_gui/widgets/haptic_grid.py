# pyqt modules
import queue
from re import A
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import math
import rospy

from core.msg import HapticStop
from core.msg import HapticActuation
from core.msg import HapticPattern
from core.AppCfg import AppCfg

################################################################################
# Grid of toggle buttons
################################################################################
class HapticGrid(QWidget):

    def __init__(self, diag_size, rows, cols, function_to_grid_index):
        """
        Params:
            diag_size   pixel size of widget
            rows        number of rows in haptic display grid
            cols        number of columns in haptic display grid
            function_to_grid_index      dictionary of {function: grid_idx} pairs for each configured tactor function (e.g. "left", "right", etc)
        """

        cfg = AppCfg()
        
        app_cfg = cfg.get_app_cfg()
        self.tactor_indecies = app_cfg['haptic']['function_to_tactor_index']
        self.faulted = False

        print(self.tactor_indecies)
        super().__init__()

        # grid definition
        self.cols = cols
        self.rows = rows
        button_size = diag_size / math.sqrt(cols**2 + rows**2)

        # validate functional grid indexes
        self.function_to_grid_index = {}
        for key in function_to_grid_index:
            grid_idx = function_to_grid_index[key]
            if grid_idx[0] >= self.rows or grid_idx[1] >= self.cols:
                rospy.logerr(f"invalid grid index ({grid_idx[0]},{grid_idx[1]}) for {key} function with haptic grid size {rows}x{cols}, removing this function from haptic grid")
            else:
                self.function_to_grid_index[key] = grid_idx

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
        #  fault: red
        self.style_fault = "background-color : red"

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
                self.buttons[(i, j)].btn_index = (i, j)
                # add to the layout
                layout.addWidget(self.buttons[(i, j)], i, j)
        
        # connect button callbacks
        for idx, button in self.buttons.items():
            button.pressed.connect(self.on_press)
            button.released.connect(self.on_release)
        
        # apply styling to tactor grid positions
        for key in self.function_to_grid_index:
            grid_idx = self.function_to_grid_index[key]
            self.buttons[grid_idx].setStyleSheet(self.style_inactive)

        self.grid_index_to_function = {v: k for k, v in function_to_grid_index.items()}
        # apply layout
        self.setLayout(layout)

        self.haptic_stop_publisher = rospy.Publisher("/feedback/haptic_stop", HapticStop, queue_size=1)
        self.haptic_publisher = rospy.Publisher("/feedback/haptic", HapticPattern, queue_size=1)


    def set_functional_tactor_states(self, functional_tactor_states):
        """
        Params:
            functional_tactor_states      dictionary of {functional_key: tactor_state} pairs for each tactor function (e.g. "left", "right", etc)
        """

        # update the state of each functional grid index
        for key, grid_idx in self.function_to_grid_index.items():
            if key in functional_tactor_states:
                tactor_state = functional_tactor_states[key]
                if tactor_state > 0:
                    self.buttons[grid_idx].setStyleSheet(self.style_active)
                else:
                    if self.faulted:
                        self.buttons[grid_idx].setStyleSheet(self.style_fault)
                    else:
                        self.buttons[grid_idx].setStyleSheet(self.style_inactive)

    def send_tactor_msg(self, btn_index):
        
        if btn_index in self.grid_index_to_function.keys():
            actuation_msg = HapticActuation()
            actuation_msg.tactorIndex = self.tactor_indecies[self.grid_index_to_function[btn_index]]
            actuation_msg.startTime = 0
            actuation_msg.endTime = 0.5
            actuation_msg.intensity = 127
            haptic_pattern_msg = HapticPattern()
            haptic_pattern_msg.actuations = [actuation_msg]
            self.haptic_publisher.publish(haptic_pattern_msg)

    def on_press(self):
        btn = self.sender()
        self.send_tactor_msg(btn.btn_index)

    def on_release(self):
        btn = self.sender()
        #self.haptic_stop_publisher.publish(HapticStop())

    def set_fault_state(self, faulted: bool):
        self.faulted = faulted

        # update the state of each functional grid index
        if self.faulted:
            for key, grid_idx in self.function_to_grid_index.items():
                self.buttons[grid_idx].setStyleSheet(self.style_fault)
        else:
            for key, grid_idx in self.function_to_grid_index.items():
                self.buttons[grid_idx].setStyleSheet(self.style_inactive)
