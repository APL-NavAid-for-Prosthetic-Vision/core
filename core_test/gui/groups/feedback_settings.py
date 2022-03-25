# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

#List of possible settings:
#odom update rate
#enable/disable haptics
#enable/disable argus
#enable/disable audio
#haptics update rate
#haptics vert/horiz fov
#haptics intensities
#argus vert/horiz fov


#feedback update rate
#userfeedback/visual size (1x1 2x2 3x3)
#userfeedback/visual background gray level
#userfeedback/visual brightness
#userfeedback/visual



class FeedbackSettingsGroup(QGroupBox):
    def __init__(self, gui):
        super().__init__("Feedback Settings")

        self.gui = gui
        feedback_settings_layout = QGridLayout()

        feedback_visual_size_label = QLabel("Visual Size:")
        self.feedback_visual_1x1_radio = QRadioButton("1x1")
        self.feedback_visual_1x1_radio.setChecked(True)
        self.feedback_visual_2x2_radio = QRadioButton("2x2")
        self.feedback_visual_3x3_radio = QRadioButton("3x3")

        feedback_visual_intensity_label = QLabel("Visual Intensity:")
        self.feedback_visual_intensity_line_edit = QLineEdit()

        feedback_visual_background_label = QLabel("Visual Background:")
        self.feedback_visual_background_line_edit = QLineEdit()

        feedback_settings_layout.addWidget(feedback_visual_size_label, 0, 0, 1, 1)
        feedback_settings_layout.addWidget(self.feedback_visual_1x1_radio, 0, 1, 1, 1)
        feedback_settings_layout.addWidget(self.feedback_visual_2x2_radio, 0, 2, 1, 1)
        feedback_settings_layout.addWidget(self.feedback_visual_3x3_radio, 0, 3, 1, 1)
        feedback_settings_layout.addWidget(feedback_visual_intensity_label, 1, 0, 1, 1)
        feedback_settings_layout.addWidget(self.feedback_visual_intensity_line_edit, 1, 1, 1, 2)
        feedback_settings_layout.addWidget(feedback_visual_background_label, 2, 0, 1, 1)
        feedback_settings_layout.addWidget(self.feedback_visual_background_line_edit, 2, 1, 1, 2)

        self.setLayout(feedback_settings_layout)


