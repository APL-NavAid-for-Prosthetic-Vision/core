# pyqt modules
from cgitb import enable
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import sys 
import os
import numpy as np

from core.srv import UpdateSettingsRequest

# custom modules
from widgets.button_grid import ButtonGrid
from widgets.rotate_widget import RotateWidget


################################################################################
# Group for stimulation control
################################################################################
class StimCont(QGroupBox):
    def __init__(self, parent):
        super().__init__("Stimulation Control")

        self.widget_parent = parent
        self.experiments_tab = parent

        # Visual Override Toggle
        output_widget = QButtonGroup()
        output_layout = QHBoxLayout()
        self.output_label = QLabel("Visaual Feedback Override: ")
        self.visual_override_enable_radio = QRadioButton("Enable")  
        self.visual_override_enable_radio.toggled.connect(self.visual_override_enable_radio_callback)  
        self.visual_override_disable_radio = QRadioButton("Disable")
        self.visual_override_disable_radio.toggled.connect(self.visual_override_disable_radio_callback)  
        self.visual_override_disable_radio.setChecked(True)
        output_layout.addWidget(self.output_label)
        output_layout.addWidget(self.visual_override_enable_radio)
        output_layout.addWidget(self.visual_override_disable_radio)
        output_widget.setLayout(output_layout)
        # output_widget.setMaximumHeight(45)

        # Visual Update Mode Toggle
        mode_widget = QGroupBox()
        mode_layout = QHBoxLayout()
        self.mode_label = QLabel("Visual Feedback Update: ")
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


    def visual_override_enable_radio_callback(self):
        if self.visual_override_enable_radio.isChecked():
            self.state_changed()

    def visual_override_disable_radio_callback(self):
        if self.visual_override_disable_radio.isChecked():
            self.state_changed()

    def state_changed(self):
        """
        Inform parent widget that a GUI value has been changed by the GUI user
        """
        self.widget_parent.state_changed()


    def get_state(self, settings: UpdateSettingsRequest):
        """
        Update the settings argument with the state info of this widget
        """

        # visual override
        if self.visual_override_enable_radio.isChecked():
            settings.override_visual_feedback = True
        else:
            settings.override_visual_feedback = False

        return settings


    def set_state(self, settings: UpdateSettingsRequest):
        """
        Set widget values to the argument settings
        Returns
            True:   settings changed
            False:  no settings changed
        """

        state_changed = False
        
        # override visual feedback
        if settings.override_visual_feedback and not self.visual_override_enable_radio.isChecked():
            self.visual_override_enable_radio.setChecked(True)
            self.visual_override_disable_radio.setChecked(False)
            state_changed = True
        elif not settings.override_visual_feedback and not self.visual_override_disable_radio.isChecked():
            self.visual_override_enable_radio.setChecked(False)
            self.visual_override_disable_radio.setChecked(True)
            state_changed = True

        return state_changed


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