# importing the required libraries 

from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *
import sys 
import os

sys.path.insert(0, os.path.dirname(__file__))
from widgets.button_grid import ButtonGrid
from widgets.rotate_widget import RotateWidget

class Window(QWidget): 
    def __init__(self): 
        super().__init__() 

        # create a grid
        self.grid = ButtonGrid(500, 300, 10, 6)
        self.rotated_grid = RotateWidget(self.grid)

        # create a button
        self.button = QPushButton("print")
        self.button.clicked.connect(self.print_button) 

        # set layout
        main_layout = QGridLayout()
        main_layout.addWidget(self.rotated_grid, 0, 0)
        main_layout.addWidget(self.button, 1, 0)
        self.setLayout(main_layout)

        # show all the widgets 
        self.update() 
        self.show() 

    # method called by button 
    def print_button(self): 
        print(self.grid.state())
        print(self.rotated_grid.state())


# create pyqt5 app 
App = QApplication(sys.argv) 

# create the instance of our Window 
window = Window() 

# start the app 
sys.exit(App.exec()) 
