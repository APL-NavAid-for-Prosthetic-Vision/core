# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import sys 
import os
import numpy as np

# custom modules
sys.path.insert(0, "../" + os.path.dirname(__file__))
from widgets.button_grid import ButtonGrid
from widgets.rotate_widget import RotateWidget


################################################################################
# Group for stimulation control
################################################################################
class StimCont(QGroupBox):
    def __init__(self):
        super().__init__("Stimulation Control")

        # Mode Button
        self.mode_button = QPushButton("Manual")
        self.mode_button.setCheckable(True) 
        self.mode_button.clicked.connect(self.modeClicked)

        # Enable Button
        self.enable_button = QPushButton("Enabled")
        self.enable_button.setCheckable(True) 
        self.enable_button.clicked.connect(self.enableClicked)

        # Update Button
        Update_button = QPushButton("Update")
        
        # Frequency Field
        freqLabel = QLabel("Frequncy:")
        self.freqLineEdit = QLineEdit("20")

        # Layout
        layout = QGridLayout()
        layout.addWidget(self.mode_button, 0, 0, 1, 2)
        layout.addWidget(self.enable_button, 1, 0, 1, 2)
        layout.addWidget(Update_button, 2, 0, 1, 2)
        layout.addWidget(freqLabel, 3, 0, 1, 1)
        layout.addWidget(self.freqLineEdit, 3, 1, 1, 1)
        self.setLayout(layout)


    # On mode button click 
    def modeClicked(self):

        # if button is checked 
        if self.mode_button.isChecked(): 
            self.mode_button.setStyleSheet("background-color : lightgrey") 
            self.mode_button.setText("Continuous")
        # if it is unchecked 
        else: 
            self.mode_button.setStyleSheet("background-color : white")
            self.mode_button.setText("Manual") 

    # Control Mode
    def mode(self): 
        if self.mode_button.isChecked(): return "Continuous"
        else: return "Manual"

    # Simulation Enabled
    def enabled(self): 
        if self.enable_button.isChecked(): return False
        else: return True

    # Frequency
    def frequency(self):
        return float(self.freqLineEdit.text())


    # On enable button click 
    def enableClicked(self):

        # if button is checked 
        if self.enable_button.isChecked(): 
            self.enable_button.setStyleSheet("background-color : lightgrey") 
            self.enable_button.setText("Disabled")
        # if it is unchecked 
        else: 
            self.enable_button.setStyleSheet("background-color : white")
            self.enable_button.setText("Enabled") 