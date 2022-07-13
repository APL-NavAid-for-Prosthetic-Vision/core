# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import sys 
import os
import numpy as np
import sip

# custom modules
from widget_base import WidgetBase
from widgets.button_grid import ButtonGrid
from widgets.rotate_widget import RotateWidget


################################################################################
# Group for creating image frames
################################################################################
class ImageGrid(WidgetBase, QGroupBox):
    
    def __init__(self, parent, grid_changed_callback=None):
        
        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self)
        #QGroupBox.__init__(self, "Image Grid")    

        # Access to entire GUI
        self.gui = parent

        # Grid Diagonal Size
        self.grid_size = 200

        # callback for grid changes by user
        self.grid_changed_callback = grid_changed_callback

        self.build_widget()


    def build_widget(self):

        # Rotating Button Grid
        self.grid = ButtonGrid(self.grid_size, 10, 6, self.grid_changed_callback)
        self.rotated_grid = RotateWidget(self, self.grid)

        # Resolution (Width)
        resWLabel = QLabel("Resolution (Width):")
        self.resWLineEdit = QLineEdit("10")

        # Resolution (Height)
        resHLabel = QLabel("Resolution (Height):")
        self.resHLineEdit = QLineEdit("6") 

        # Resolution (Intensity)
        intLabel = QLabel("Intensity:")
        self.intLineEdit = QLineEdit("31")
        self.intLineEdit.textChanged[str].connect(self.intensityChanged)

        # Clear Button
        clear_button = QPushButton("Clear and Update Resolution")
        clear_button.clicked.connect(self.clear)

        # Inputs layout
        input_layout = QGridLayout()
        input_widget = QWidget()
        input_layout.addWidget(resWLabel, 0, 0, 1, 1)
        input_layout.addWidget(self.resWLineEdit, 0, 1, 1, 1)
        input_layout.addWidget(resHLabel, 1, 0, 1, 1)
        input_layout.addWidget(self.resHLineEdit, 1, 1, 1, 1)
        input_layout.addWidget(intLabel, 2, 0, 1, 1)
        input_layout.addWidget(self.intLineEdit, 2, 1, 1, 1)
        input_layout.addWidget(clear_button, 3, 0, 1, 2)
        input_widget.setLayout(input_layout)

        # widget layout
        self.layout = QGridLayout()
        self.layout.addWidget(self.rotated_grid, 0, 0, 1, 1)
        self.layout.addWidget(input_widget, 1, 0, 1, 1)
        self.setLayout(self.layout)


    ### Button callbacks
    # clear button
    def clear(self): 

        # ### Verify Resolution of Existing Frames
        # # Return if frame sequence is empty
        # if len(self.gui.seq_win.frame_sequence) != 0:

        #     # Get first grid in frame sequenceimg_grid
        #     grid = self.gui.seq_win.frame_sequence[0]['frame_grid']

        #     # Check if resolution has changed
        #     if (int(self.resHLineEdit.text()) != np.shape(grid)[0] or
        #         int(self.resWLineEdit.text()) != np.shape(grid)[1]):
        #         reply = QMessageBox.StandardButton()
        #         prompt = "Frame sequence resolution has changed. Clear existing frame sequence?"
        #         reply = QMessageBox.question(self, "Confirm", prompt, 
        #                                      QMessageBox.Ok|QMessageBox.Cancel)
        #         if (reply == QMessageBox.Ok):
        #             self.gui.seq_win.clearSequence()
        #         else:
        #             return

        ### Update Grid
        # Disable Updates
        self.setUpdatesEnabled(False)

        # Create new grid, add to layout
        new_grid = ButtonGrid(self.grid_size, self.getWidth(), self.getHeight())
        new_rotated_grid = RotateWidget(new_grid)
        new_rotated_grid.spin_box.setValue(self.rotated_grid.getState())
        self.layout.addWidget(new_rotated_grid, 0, 0, 1, 1)
        self.setLayout(self.layout)

        # Delete old rotated grid
        self.layout.removeWidget(self.rotated_grid)
        sip.delete(self.rotated_grid)
        self.rotated_grid = None

        # Set grid to new grid
        self.grid = new_grid
        self.rotated_grid = new_rotated_grid

        # Enable Updates
        self.setUpdatesEnabled(True)

        # Change intensity
        self.grid.setIntensity(int(self.intLineEdit.text()))

        # Hit update button in stimulation control
        self.gui.updateClicked()  


    ### Getter functions
    def getWidth(self): 
        try:
            value = int(self.resWLineEdit.text())
            if value != 0:
                return value
            else:
                return 1
        except ValueError:
            return 10      

    def getHeight(self): 
        try:
            value = int(self.resHLineEdit.text())
            if value != 0:
                return value
            else:
                return 1
        except ValueError:
            return 6 

    def getRotation(self): return self.rotated_grid.getState()

    def getGrid(self): return self.grid.getState()


    ## Setter functions
    def setWidth(self, width): self.resWLineEdit.setText(str(width))

    def setHeight(self, height): self.resHLineEdit.setText(str(height))

            
    #---------------------
    # Qt Slots
    #
    #  NOTE: the decorator @pyqtSlot() is optional, but is required in some cases
    #        and has the advantage of reducing the amount of memory used and is slightly faster
    #
    #---------------------

    @pyqtSlot(str)    
    def intensityChanged(self, text):
        """
        Text field callback
        """
        try:
            self.grid.setIntensity(int(text))
        except ValueError:
            self.grid.setIntensity(0)
