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

        # Color table for list icons
        self.COLORTABLE=[]
        for i in range(256): self.COLORTABLE.append(qRgb(i,i,i))

        # Frame Info Group
        info_group = QGroupBox("Frame Info")
        self.info = QLabel("Frame 0 of 0")
        self.frame_name_line_edit = QLineEdit("")
        change_frame_button = QPushButton("Change Name")
        change_frame_button.clicked.connect(self.changeFrameNameClicked)
        info_layout = QGridLayout()
        info_layout.addWidget(self.frame_name_line_edit, 0, 0, 1, 1)
        info_layout.addWidget(change_frame_button, 0, 1, 1, 1)
        info_layout.addWidget(self.info, 1, 0, 1, 2)
        info_group.setLayout(info_layout)

        # Frame Sequence Group
        sequence_group = QGroupBox("Frame Sequence")
        self.widget_list = QListWidget()
        self.widget_list.setIconSize(QSize(100, 100))
        self.widget_list.currentItemChanged.connect(self.currentItemChanged)
        self.widget_list.setDragDropMode(QAbstractItemView.InternalMove)
        self.widget_list.model().rowsMoved.connect(self.rowsMoved)
        self.sequence_name_line_edit = QLineEdit("Sequence0")
        sequence_layout = QVBoxLayout()
        sequence_layout.addWidget(self.sequence_name_line_edit)
        sequence_layout.addWidget(self.widget_list)
        sequence_group.setLayout(sequence_layout)

        # Overall Layout
        layout = QVBoxLayout()
        layout.addWidget(info_group, 1)
        layout.addWidget(sequence_group, 6)
        self.setLayout(layout)

        # Frame Sequence
        self.frame_sequence = []


    ### List callbacks
    # Rows moved (due to drag and drop)
    def rowsMoved(self, sourceParent, sourceStart, sourceEnd, destinationParent, destinationRow):

        # Modify widget indexing
        start = min(sourceStart, destinationRow)
        end = max(sourceStart, destinationRow)
        if destinationRow < sourceStart: end += 1
        for i in range(start, end):
            item = self.widget_list.item(i)
            item.setText(str(i+1) + ": " + item.text().split(": ",1)[1])    

        # Modify frame sequence
        frame = self.frame_sequence[sourceStart]
        del self.frame_sequence[sourceStart]
        if destinationRow > sourceStart:
            self.frame_sequence.insert(destinationRow-1, frame)
        else:        
            self.frame_sequence.insert(destinationRow, frame)


    # Current Item Changed (due to selecting new item, adding/deleting items)
    def currentItemChanged(self, curr_item, prev_item):

        # Get current row
        row = self.widget_list.row(curr_item)
        if row == -1: return

        # Modify displayed grid
        self.gui.img_grid.grid.setState(np.copy(self.frame_sequence[row]["frame_grid"]))

        # Update display info
        self.info.setText("Frame " + str(row+1) + " of  " + str(self.widget_list.count()))
        self.frame_name_line_edit.setText(self.frame_sequence[row]["frame_name"])

        # Change replace line edit
        self.gui.seq_cont.replace_line_edit.setText(str(row+1))


    ### Button Callbacks
    # change name button 
    def changeFrameNameClicked(self):

        # Get current row and item
        row = self.widget_list.currentRow()
        item = self.widget_list.currentItem()
        if item is None: return

        # Update name in frame sequence and widget list
        self.frame_sequence[row]["frame_name"] = self.frame_name_line_edit.text()
        item.setText(item.text().split(": ",1)[0] + ": " + self.frame_name_line_edit.text())


    ### Helper functions
    # add frame to sequence
    def addFrame(self, frame_name, grid):

        # Get current row
        row = self.widget_list.currentRow()

        # Create icon from grid
        height, width = grid.shape[:2]
        img = grid * 8
        img = np.require(img.data, np.uint8, 'C')
        qimg = QImage(img, width, height, width, QImage.Format_Indexed8)
        qimg.setColorTable(self.COLORTABLE)
        qpix = QPixmap.fromImage(qimg)
        qpix = qpix.scaled(100, 100, Qt.KeepAspectRatio)
        qicon = QIcon(qpix)

        # Add new item to widget list
        item = QListWidgetItem(qicon, str(row+2) + ": " + frame_name)
        self.widget_list.insertItem(row+1, item)

        # Add new frame to frame sequence
        self.frame_sequence.insert(row+1, {
            "frame_name": frame_name,
            "frame_grid": grid})

        # Set current row to new item
        self.widget_list.setCurrentRow(row+1)

        # Change info text
        self.info.setText("Frame " + str(row+2) + " of  " + str(self.widget_list.count()))

        # Renumber widget list
        for i in range(row+2, self.widget_list.count()):
            item = self.widget_list.item(i)
            item.setText(str(i+1) + ": " + item.text().split(": ",1)[1])


    # delete frame from sequence
    def deleteFrame(self):

        # Get current row
        row = self.widget_list.currentRow()
        if row == -1: return

        # Remove item from widget list
        self.widget_list.takeItem(row)

        # Delete element from frame sequence
        del self.frame_sequence[row]

        # Change info text
        row = self.widget_list.currentRow()
        if row == -1: 
            self.info.setText("Frame 0 of 0")
            return
        self.info.setText(self.frame_sequence[row]["frame_name"] + ": Frame " + 
                          str(row) + " of  " + str(self.widget_list.count()))

        # Renumber widget list
        for i in range(row, self.widget_list.count()):
            item = self.widget_list.item(i)
            item.setText(str(i+1) + ": " + item.text().split(": ",1)[1])


    # replace frame with grid state
    def replaceFrame(self, frame_idx):

        # get item
        item = self.widget_list.item(frame_idx)

        # get grid
        grid = self.gui.img_grid.getGrid()

        # create icon
        height, width = grid.shape[:2]
        img = grid * 8
        img = np.require(img.data, np.uint8, 'C')
        qimg = QImage(img, width, height, width, QImage.Format_Indexed8)
        qimg.setColorTable(self.COLORTABLE)
        qpix = QPixmap.fromImage(qimg)
        qpix = qpix.scaled(100, 100, Qt.KeepAspectRatio)
        qicon = QIcon(qpix)

        # Replace frame
        item.setIcon(qicon)
        self.frame_sequence[frame_idx]["frame_grid"] = grid


    # clear sequence
    def clearSequence(self):

        # clear frame sequence
        self.frame_sequence = []

        # clear widget list
        self.widget_list.clear()

        # clear frame name
        self.frame_name_line_edit.setText("")

        # Update display info
        self.info.setText("Selected Frame: \n Frame 0 of 0")


    # set sequence
    def setSequence(self, frame_sequence, frame_sequence_name):

        # clear sequence
        self.clearSequence()

        # save frame sequence
        self.frame_sequence = frame_sequence

        # for each frame
        for i in range(len(frame_sequence)):

            # update grid
            grid = frame_sequence[i]["frame_grid"]

            # update icon
            height, width = grid.shape[:2]
            img = grid * 8
            img = np.require(img.data, np.uint8, 'C')
            qimg = QImage(img, width, height, width, QImage.Format_Indexed8)
            qimg.setColorTable(self.COLORTABLE)
            qpix = QPixmap.fromImage(qimg)
            qpix = qpix.scaled(100, 100, Qt.KeepAspectRatio)
            qicon = QIcon(qpix)

            # add to widget list
            item = QListWidgetItem(qicon, str(i+1) + ": " + frame_sequence[i]["frame_name"])
            self.widget_list.addItem(item)

        # update sequence name
        self.sequence_name_line_edit.setText(frame_sequence_name)


    # Get frame sequence and sequence name
    def getSequence(self):
        return self.frame_sequence, self.sequence_name_line_edit.text()