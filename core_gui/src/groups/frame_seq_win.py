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
    def __init__(self, gui):
        super().__init__("Frame Sequence Window")

        # Access to entire gui
        self.gui = gui

        # Info Group
        info_group = QGroupBox("Frame Info")
        info = QLabel("Selected Frame: \n Frame X of Y")
        info_layout = QVBoxLayout()
        info_layout.addWidget(info)
        info_group.setLayout(info_layout)

        # Frame Group
        sequence_group = QGroupBox("Frame Sequence")
        self.frame_seq = QListWidget()
        self.frame_seq.currentItemChanged.connect(self.listwidgetclicked)
        sequence_layout = QVBoxLayout()
        sequence_layout.addWidget(self.frame_seq)
        sequence_group.setLayout(sequence_layout)

        # Layout
        layout = QVBoxLayout()
        layout.addWidget(info_group, 1)
        layout.addWidget(sequence_group, 3)
        self.setLayout(layout)

        # Frame Sequence
        self.frame_sequence = []

        # Starter Frame
        self.frame_sequence.append({
            "frame_number": 0,
            "frame_name": "Frame 0",
            "frame_grid": np.zeros((6, 10))})
        item = QListWidgetItem("0: Frame 0\n")
        self.frame_seq.addItem(item)

    def listwidgetclicked(self, curr_item, prev_item):
        num = self.frame_seq.row(curr_item)
        print(self.frame_sequence[num]["frame_grid"])
        self.gui.img_grid.grid.setState(np.copy(self.frame_sequence[num]["frame_grid"]))
