# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import sys 
import os
import numpy as np
import pickle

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
        save_button.clicked.connect(self.saveClicked)

        # Load Button
        load_button = QPushButton("Load")
        load_button.clicked.connect(self.loadClicked)

        # Clear Button
        clear_button = QPushButton("Clear")
        clear_button.clicked.connect(self.clearClicked)

        # Play Button
        self.play_button = QPushButton("Play")
        self.play_button.setCheckable(True) 
        self.play_button.clicked.connect(self.playClicked)
        self.play_line_edit = QLineEdit("1")
        self.play_line_edit.setMinimumSize(QSize(35, 25))
        self.play_line_edit.setMaximumSize(QSize(35, 25))
        
        # Sequence Group
        seq_group = QGroupBox("Sequence")
        seq_layout = QGridLayout()
        seq_layout.addWidget(save_button, 0, 0, 1, 2)
        seq_layout.addWidget(load_button, 1, 0, 1, 2)
        seq_layout.addWidget(clear_button, 2, 0, 1, 2)
        seq_layout.addWidget(self.play_button, 3, 0, 1, 1)
        seq_layout.addWidget(self.play_line_edit, 3, 1, 1, 1)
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
        self.replace_line_edit = QLineEdit("0")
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
        self.num_frames_added = 0


    ### Button Callbacks
    # Saved button
    def saveClicked(self):

        # Get filename to save to
        filename = QFileDialog.getSaveFileName(self, "Save File", "", "*.frseq")[0]
        if len(filename) < 7:
            filename = filename + ".frseq"
        elif filename[-6:] != ".frseq":
            filename = filename + ".frseq"

        # Add all needed data to python dictionary
        frseq = {}
        frseq["width"] = self.gui.img_grid.getWidth()
        frseq["height"] = self.gui.img_grid.getHeight()
        frseq["rot"] = self.gui.img_grid.getRotation()
        frseq["freq"] = self.gui.stim_cont.getFrequency()
        frseq["num_frames_added"] = self.num_frames_added
        frseq["frame_seq"], frseq["frame_seq_name"] = self.gui.seq_win.getSequence()

        # Save using pickle
        with open(filename, 'wb') as f:
            pickle.dump(frseq, f, protocol=pickle.HIGHEST_PROTOCOL)


    # Load button
    def loadClicked(self):

        # Get filename
        filename = QFileDialog.getOpenFileName(self, "Open File", "", "*.frseq")[0]

        # Load data using pickle
        with open(filename, 'rb') as f:
            frseq = pickle.load(f)

        # Load data from python dictionary
        self.gui.img_grid.setWidth(frseq["width"])
        self.gui.img_grid.setHeight(frseq["height"])
        self.gui.img_grid.rotated_grid.setState(frseq["rot"])
        self.gui.stim_cont.setFrequency(frseq["freq"])
        self.gui.seq_win.setSequence(frseq["frame_seq"], frseq["frame_seq_name"])
        self.num_frames_added = frseq["num_frames_added"]

        # Clear grid
        self.gui.img_grid.clear()


    # Add button
    def addClicked(self):

        # Increment number of frames added
        self.num_frames_added += 1

        # Frame Name
        frame_name = "Frame" + str(self.num_frames_added)
        curItem = self.gui.seq_win.widget_list.currentItem()
        curName = self.gui.seq_win.frame_name_line_edit.text()
        if curItem is not None:
            if (curItem.text().split(": ",1)[1] != curName):
                frame_name = curName

        # Get grid
        grid = self.gui.img_grid.getGrid()

        # Add Frame
        self.gui.seq_win.addFrame(frame_name, grid)


    # Replace Button
    def replaceClicked(self):

        # Frame idx
        try:
            value = int(self.replace_line_edit.text())
            if value == 0:
                value = 1
        except ValueError:
            value = 1

        frame_idx = value-1

        # Replace frame
        self.gui.seq_win.replaceFrame(frame_idx)


    # Delete Button
    def deleteClicked(self):

        # Delete Frame
        self.gui.seq_win.deleteFrame()


    # Dynamic Button
    def dynamicClicked(self):

        if self.dynamic_button.isChecked(): self.num_frames_added += 1

        # Frame Name
        frame_name_init = "Frame" + str(self.num_frames_added)
        curItem = self.gui.seq_win.widget_list.currentItem()
        curName = self.gui.seq_win.frame_name_line_edit.text()
        if curItem is not None:
            if (curItem.text().split(": ",1)[1] != curName):
                frame_name_init = curName

        # if button is checked 
        if self.dynamic_button.isChecked(): 
            self.dynamic_button.setStyleSheet("background-color : lightgrey") 
            self.dynamic_button.setText("Stop Dynamic")
            # Start recording
            self.gui.img_grid.grid.startRecord()
        # if it is unchecked 
        else: 
            self.dynamic_button.setStyleSheet("background-color : white")
            self.dynamic_button.setText("Start Dynamic") 
            # Stop recording
            grids = self.gui.img_grid.grid.stopRecord()
            # Add new frames
            for i in range(len(grids)):
                frame_name = frame_name_init + "_dyn" + str(i)
                self.gui.seq_win.addFrame(frame_name, grids[i])


    # Clear Button
    def clearClicked(self):

        # Clear Sequence
        self.gui.seq_win.clearSequence()
        self.num_frames_added = 0
            
    # Play Button
    def playClicked(self):

        # if button is checked:
        if self.play_button.isChecked(): 
            self.play_button.setStyleSheet("background-color : lightgrey") 
            self.play_button.setText("Pause")
            # self.gui.manual_output_grid = \
            #     self.gui.seq_win.frame_sequence[int(self.play_line_edit.text())-1:]
        # if it is unchecked
        else:
            self.play_button.setStyleSheet("background-color : white")
            self.play_button.setText("Play") 
            # Output Sequence


    ### Getters
    def getPlaybackCount(self):
        try:
            value = int(self.play_line_edit.text())
            if value != 0:
                return value
            else:
                return 1
        except ValueError:
            return 1  

    ### Setters
    def setPlaybackCount(self, count):
        self.play_line_edit.setText(str(count))

    def playbackPlaying(self):
        return self.play_button.isChecked()

            

