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


################################################################################
# Group for frame sequence window
################################################################################
class FrameSeqWin(QGroupBox):
    def __init__(self):
        super().__init__("Frame Sequence Window")

        # Info Group
        info_group = QGroupBox("Frame Info")
        info = QLabel("Selected Frame: \n Frame X of Y")
        info_layout = QVBoxLayout()
        info_layout.addWidget(info)
        info_group.setLayout(info_layout)

        # Frame Group
        sequence_group = QGroupBox("Frame Sequence")
        frame_seq = QListWidget()
        sequence_layout = QVBoxLayout()
        sequence_layout.addWidget(frame_seq)
        sequence_group.setLayout(sequence_layout)

        # Layout
        layout = QVBoxLayout()
        layout.addWidget(info_group, 1)
        layout.addWidget(sequence_group, 3)
        self.setLayout(layout)

        # Frame Sequence
        self.frame_sequence = []

        # Example
        for i in range(10):
            self.frame_sequence.append({
                "frame_number": i,
                "frame_name": "Frame " + str(i),
                "frame_grid": np.zeros((6, 10)),
                "list_item": QListWidgetItem("Frame Name: Frame" + str(i) + "\nFrame Number: "+str(i)+"\n")})
            frame_seq.addItem(self.frame_sequence[i]["list_item"])