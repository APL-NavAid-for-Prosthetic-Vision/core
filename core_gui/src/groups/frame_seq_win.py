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
        self.info = QLabel("Selected Frame: \n Frame -1 of 1")
        info_layout = QVBoxLayout()
        info_layout.addWidget(self.info)
        info_group.setLayout(info_layout)

        # Frame Group
        sequence_group = QGroupBox("Frame Sequence")
        self.widget_list = QListWidget()
        self.widget_list.currentItemChanged.connect(self.listwidgetselected)
        # self.widget_list.setDragDropMode(QAbstractItemView.InternalMove)

        sequence_layout = QVBoxLayout()
        sequence_layout.addWidget(self.widget_list)
        sequence_group.setLayout(sequence_layout)

        # Layout
        layout = QVBoxLayout()
        layout.addWidget(info_group, 1)
        layout.addWidget(sequence_group, 5)
        self.setLayout(layout)

        # Frame Sequence
        self.frame_sequence = []

        # Starter Frame
        self.frame_sequence.append({
            "frame_name": "Frame 0",
            "frame_grid": np.zeros((6, 10))})
        item = QListWidgetItem("Frame 0")
        self.widget_list.addItem(item)


    def listwidgetselected(self, curr_item, prev_item):

        # Get current row
        row = self.widget_list.row(curr_item)
        if row == -1: return

        # Modify displayed grid
        self.gui.img_grid.grid.setState(np.copy(self.frame_sequence[row]["frame_grid"]))

        # Update display info
        self.info.setText("Selected Frame: \n Frame " + str(row+1) + " of  " + str(self.widget_list.count()))

        # Change replace line edit
        self.gui.seq_cont.replace_line_edit.setText(str(row+1))


    def addFrame(self, frame_name, grid):

        # Get current row
        row = self.widget_list.currentRow()

        # Add new item to widget list
        item = QListWidgetItem(frame_name)
        self.widget_list.insertItem(row+1, item)

        # Add new frame to frame sequence
        self.frame_sequence.insert(row+1, {
            "frame_name": frame_name,
            "frame_grid": grid})

        # Set current row
        self.widget_list.setCurrentRow(row+1)

        # Change info text
        self.info.setText("Selected Frame: \n Frame " + str(row+2) + " of  " + str(self.widget_list.count()))


    def deleteFrame(self):

        # Get current row
        row = self.widget_list.currentRow()

        # Remove item from widget list
        self.widget_list.takeItem(row)

        # Delete element
        del self.frame_sequence[row]

        # Change info text
        self.info.setText("Selected Frame: \n Frame " + str(row+1) + " of  " + str(self.widget_list.count()))


    def replaceFrame(self, frame_idx, frame_name):

        # Replace frame
        self.frame_sequence[frame_idx]["frame_grid"] = self.gui.img_grid.grid.state()

    
    def clearSequence(self):

        self.frame_sequence = []

        self.widget_list.clear()

        # Update display info
        self.info.setText("Selected Frame: \n Frame -1 of 0")