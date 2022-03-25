# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

# python modules
import sys 
import os
import numpy as np
import pickle

# Get filename
App = QApplication(sys.argv) 
filename = QFileDialog.getOpenFileName(QWidget(), "Open File", "", "*.frseq")[0]

# Load data using pickle
with open(filename, 'rb') as f:
    frseq = pickle.load(f)

# Load data from python dictionary
print("Width: " +  str(frseq["width"]))
print("Height: " +  str(frseq["height"]))
print("Rotation: " +  str(frseq["rot"]))
print("Frequency: " +  str(frseq["freq"]))
print("Frame Sequence Name: " + str(frseq["frame_seq_name"]))
print("Frame Sequence:\n",  frseq["frame_seq"])