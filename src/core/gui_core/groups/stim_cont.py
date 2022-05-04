# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import sys 
import os
import numpy as np

# custom modules
from widgets.button_grid import ButtonGrid
from widgets.rotate_widget import RotateWidget


################################################################################
# Group for stimulation control
################################################################################
class StimCont(QGroupBox):
    def __init__(self, gui):
        super().__init__("Stimulation Control")

        # Access to entire GUI
        self.experiments_tab = gui

        # Enable Toggle
        output_widget = QGroupBox()
        output_layout = QHBoxLayout()
        self.output_label = QLabel("Visaual Feedback Override: ")
        self.visual_override_enable_radio = QRadioButton("Enable")  
        self.visual_override_enable_radio.toggled.connect(self.enable_visual_override)  
        self.visual_override_disable_radio = QRadioButton("Disable")
        self.visual_override_disable_radio.setChecked(True)
        output_layout.addWidget(self.output_label)
        output_layout.addWidget(self.visual_override_enable_radio)
        output_layout.addWidget(self.visual_override_disable_radio)
        output_widget.setLayout(output_layout)
        # output_widget.setMaximumHeight(45)

        # Mode Toggle
        mode_widget = QGroupBox()
        mode_layout = QHBoxLayout()
        self.mode_label = QLabel("Visual Feedback Udate: ")
        self.manual_radio = QRadioButton("Manual")
        self.manual_radio.setChecked(True)
        self.continuous_radio = QRadioButton("Continuous")
        mode_layout.addWidget(self.mode_label)
        mode_layout.addWidget(self.manual_radio)
        mode_layout.addWidget(self.continuous_radio)
        mode_widget.setLayout(mode_layout)
        # mode_widget.setMaximumHeight(45)
        
        # Update Button
        update_button = QPushButton("Manually Update")
        update_button.clicked.connect(self.updateClicked)

        # Frequency Field
        freqLabel = QLabel("Frequency:")
        self.freqLineEdit = QLineEdit("20")

        # Layout
        layout = QGridLayout()
        layout.addWidget(output_widget, 0, 0, 1, 2)
        layout.addWidget(mode_widget, 1, 0, 1, 2)
        layout.addWidget(update_button, 2, 0, 1, 2)
        layout.addWidget(freqLabel, 3, 0, 1, 1)
        layout.addWidget(self.freqLineEdit, 3, 1, 1, 1)
        self.setLayout(layout)


    def enable_visual_override(self):
        if self.visual_override_enable_radio.isChecked():
            self.experiments_tab.gui_window.settings_tab.override_visual_feedback = True
        else:
            self.experiments_tab.gui_window.settings_tab.override_visual_feedback = False
        
        self.experiments_tab.gui_window.update_settings_service_call()

    def disable_override(self):
        if self.visual_override_disable_radio.isChecked():
            self.experiments_tab.gui_window.settings_tab.override_visual_feedback = False
        else:
            self.experiments_tab.gui_window.settings_tab.override_visual_feedback = True

    # update button
    def updateClicked(self):
        self.experiments_tab.manual_output_grid = self.experiments_tab.img_grid.getGrid()
        
    ### Getter functions
    # Control Mode
    def getMode(self): 
        if self.continuous_radio.isChecked(): return "Continuous"
        else: return "Manual"

    # Simulation Enabled
    def getOverride(self): 
        if self.visual_override_enable_radio.isChecked(): return True
        else: return False

    # Frequency
    def getFrequency(self):
        while True:
            try:
                value = float(self.freqLineEdit.text())
                if value != 0.0:
                    return value
            except ValueError:
                pass        


    ### Setter functions
    # Set Frequency
    def setFrequency(self, freq):
        return self.freqLineEdit.setText(str(freq))