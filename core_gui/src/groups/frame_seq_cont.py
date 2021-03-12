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
    def __init__(self, gui):
        super().__init__("Frame Sequence Control")

        # Access to entire gui
        self.gui = gui

        # Save Button
        save_button = QPushButton("Save")

        # Load Button
        load_button = QPushButton("Load")

        # Clear Button
        clear_button = QPushButton("Clear")
        clear_button.clicked.connect(self.clearClicked)

        # Play Button
        play_button = QPushButton("Play")
        play_button.clicked.connect(self.playClicked)
        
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
        add_button.clicked.connect(self.addClicked)

        # Delete Button
        delete_button = QPushButton("Delete")
        delete_button.clicked.connect(self.deleteClicked)

        # Replace Button
        replace_button = QPushButton("Replace")
        replace_button.clicked.connect(self.replaceClicked)
        self.replace_line_edit = QLineEdit("-1")
        self.replace_line_edit.setMinimumSize(QSize(35, 25))
        self.replace_line_edit.setMaximumSize(QSize(35, 25))

        # Dynamic Button
        self.dynamic_button = QPushButton("Start Dynamic")
        self.dynamic_button.setCheckable(True) 
        self.dynamic_button.clicked.connect(self.dynamicClicked)

        # Frame Group
        frame_group = QGroupBox("Frame")
        frame_layout = QGridLayout()
        frame_layout.addWidget(add_button, 0, 0, 1, 2)
        frame_layout.addWidget(delete_button, 1, 0, 1, 2)
        frame_layout.addWidget(replace_button, 2, 0, 1, 1)
        frame_layout.addWidget(self.replace_line_edit, 2, 1, 1, 1)
        frame_layout.addWidget(self.dynamic_button, 3, 0, 1, 2)
        frame_group.setLayout(frame_layout)

        # Layout
        layout = QHBoxLayout()
        layout.addWidget(seq_group)
        layout.addWidget(frame_group)
        self.setLayout(layout)

        # Number of added frames for counting
        self.num_frames = 0


    def addClicked(self):

        self.num_frames += 1

        # Initial Frame Name
        frame_name = "Frame" + str(self.num_frames)

        # Get grid
        grid = self.gui.img_grid.grid.state()

        # Add Frame
        self.gui.seq_win.addFrame(frame_name, grid)

        

    def replaceClicked(self):

        # Frame idx
        frame_idx = int(self.replace_line_edit.text())-1

        # Replace frame
        self.gui.seq_win.replaceFrame(frame_idx)


    def deleteClicked(self):

        # Delete Frame
        self.gui.seq_win.deleteFrame()


    def dynamicClicked(self):

        self.num_frames += 1

        # Initial Frame Name
        frame_name_init = "Frame" + str(self.num_frames)

        # if button is checked 
        if self.dynamic_button.isChecked(): 
            self.dynamic_button.setStyleSheet("background-color : lightgrey") 
            self.dynamic_button.setText("Stop Dynamic")
            self.gui.img_grid.grid.startRecord()
        # if it is unchecked 
        else: 
            self.dynamic_button.setStyleSheet("background-color : white")
            self.dynamic_button.setText("Start Dynamic") 
            grids = self.gui.img_grid.grid.stopRecord()

            for i in range(len(grids)):
                frame_name = frame_name_init + "_dyn" + str(i)
                self.gui.seq_win.addFrame(frame_name, grids[i])

    def clearClicked(self):

        # Clear Sequence
        self.gui.seq_win.clearSequence()
        self.num_frames = 0
            
    def playClicked(self):

        # Clear Sequence
        self.gui.manual_output_grid = self.gui.seq_win.frame_sequence
            

