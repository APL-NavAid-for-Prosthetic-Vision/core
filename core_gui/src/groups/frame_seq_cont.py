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
# Group for frame sequence control
################################################################################
class FrameSeqCont(QGroupBox):
    def __init__(self):
        super().__init__("Frame Sequence Control")

        # Save Button
        save_button = QPushButton("Save")

        # Load Button
        load_button = QPushButton("Load")

        # Clear Button
        clear_button = QPushButton("Clear")

        # Play Button
        play_button = QPushButton("Play")
        
        # Sequence Group
        seq_group = QGroupBox("Sequence")
        seq_layout = QVBoxLayout()
        seq_layout.addWidget(save_button)
        seq_layout.addWidget(load_button)
        seq_layout.addWidget(clear_button)
        seq_layout.addWidget(play_button)
        seq_group.setLayout(seq_layout)

        # Add Button
        add_button = QPushButton("Add")

        # Delete Button
        delete_button = QPushButton("Delete")

        # Replace Button
        replace_button = QPushButton("Replace")

        # Dynamic Button
        dynamic_button = QPushButton("Start Dynamic")
        
        # Frame Group
        frame_group = QGroupBox("Frame")
        frame_layout = QVBoxLayout()
        frame_layout.addWidget(add_button)
        frame_layout.addWidget(delete_button)
        frame_layout.addWidget(replace_button)
        frame_layout.addWidget(dynamic_button)
        frame_group.setLayout(frame_layout)

        # Layout
        layout = QHBoxLayout()
        layout.addWidget(seq_group)
        layout.addWidget(frame_group)
        self.setLayout(layout)