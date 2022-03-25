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
#argus vert/horiz fov

#feedback update rate
#userfeedback/visual size (1x1 2x2 3x3)
#userfeedback/visual background gray level
#userfeedback/visual brightness
#userfeedback/visual 


class ExperimentSettingsGroup(QGroupBox):
    def __init__(self, gui):
        super().__init__("Experiment Settings")

        self.gui = gui
        experiment_settings_layout = QGridLayout()
        
        #haptics settings
        haptics_group = QGroupBox("Haptics")
        haptics_layout = QGridLayout()
        
        enable_haptics_label = QLabel("Haptics: ")
        self.enable_haptics_radio = QRadioButton("Enable")
        self.enable_haptics_radio.setChecked(True)
        self.disable_haptics_radio = QRadioButton("Disable")
        
        haptics_update_label = QLabel("Update Rate:")
        self.haptics_update_line_edit = QLineEdit("5")

        haptics_horiz_fov_label = QLabel("Horizontal fov")
        self.haptics_horiz_fov_line_edit = QLineEdit()

        haptics_vert_fov_label = QLabel("Vertical fov")
        self.haptics_vert_fov_line_edit = QLineEdit()

        haptics_layout.addWidget(enable_haptics_label, 0, 0, 1, 1)
        haptics_layout.addWidget(self.enable_haptics_radio, 0, 1, 1, 1)
        haptics_layout.addWidget(self.disable_haptics_radio, 0, 2, 1, 1)
        haptics_layout.addWidget(haptics_update_label, 1, 0, 1, 1)
        haptics_layout.addWidget(self.haptics_update_line_edit, 1, 1, 1, 2)
        haptics_layout.addWidget(haptics_horiz_fov_label, 2, 0, 1, 1)
        haptics_layout.addWidget(self.haptics_horiz_fov_line_edit, 2, 1, 1, 2)
        haptics_layout.addWidget(haptics_vert_fov_label, 3, 0, 1, 1)
        haptics_layout.addWidget(self.haptics_vert_fov_line_edit, 3, 1, 1, 2)
        haptics_group.setLayout(haptics_layout)

        #argus settings
        argus_group = QGroupBox("Argus")
        argus_layout = QGridLayout()

        enable_argus_label = QLabel("Argus: ")
        self.enable_argus_radio = QRadioButton("Enable")
        self.enable_argus_radio.setChecked(True)
        self.disable_argus_radio = QRadioButton("Disable")

        argus_horiz_fov_label = QLabel("Horizontal fov")
        self.argus_horiz_fov_line_edit = QLineEdit()

        argus_vert_fov_label = QLabel("Vertical fov")
        self.argus_vert_fov_line_edit = QLineEdit()

        argus_layout.addWidget(enable_argus_label, 0, 0, 1, 1)
        argus_layout.addWidget(self.enable_argus_radio, 0, 1, 1, 1)
        argus_layout.addWidget(self.disable_argus_radio, 0, 2, 1, 1)
        argus_layout.addWidget(argus_horiz_fov_label, 2, 0, 1, 1)
        argus_layout.addWidget(self.argus_horiz_fov_line_edit, 2, 1, 1, 2)
        argus_layout.addWidget(argus_vert_fov_label, 3, 0, 1, 1)
        argus_layout.addWidget(self.argus_vert_fov_line_edit, 3, 1, 1, 2)
        argus_group.setLayout(argus_layout)


        #audio settings
        audio_group = QGroupBox("Audio")
        audio_layout = QGridLayout()

        enable_audio_label = QLabel("Audio: ")
        self.enable_audio_radio = QRadioButton("Enable")
        self.enable_audio_radio.setChecked(True)
        self.disable_audio_radio = QRadioButton("Disable")

        audio_layout.addWidget(enable_audio_label, 0, 0, 1, 1)
        audio_layout.addWidget(self.enable_audio_radio, 0, 1, 1, 1)
        audio_layout.addWidget(self.disable_audio_radio, 0, 2, 1, 1)
        audio_group.setLayout(audio_layout)

        experiment_settings_layout.addWidget(haptics_group, 0, 0, 1, 1)
        experiment_settings_layout.addWidget(argus_group, 1, 0, 1, 1)
        experiment_settings_layout.addWidget(audio_group, 2, 0, 1, 1)
        self.setLayout(experiment_settings_layout)
        