# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

from widget_base import WidgetBase
from core.srv import GUISettingsRequest, GUISettingsResponse


class RosbagControl(WidgetBase, QGroupBox):
    
    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Rosbag Recording")

        self.build_widget()


    def build_widget(self):

        # initialized variable prevents sending GUI state changes for value initialization
        # while building GUI
        self.widget_initialized = False

        # reference variables
        self.default_rosbag_config_dir = "/"

        # Rosbag Recording
        # start recording button
        self.start_rosbag_recording_button = QPushButton("Start Recording")
        self.start_rosbag_recording_button.clicked.connect(self.start_recording_clicked_callback)
        # stop recording button
        self.stop_rosbag_recording_button = QPushButton("Stop Recording")
        self.stop_rosbag_recording_button.clicked.connect(self.stop_recording_clicked_callback)
        # rosbag output file
        rosbag_output_file_label = QLabel("Rosbag Output Prefix")
        self.rosbag_output_file_editor = QLineEdit("")
        # rosbag config file
        self.rosbag_config_file_button = QPushButton("Set Rosbag Config File")
        self.rosbag_config_file_button.clicked.connect(self.config_file_clicked_callback)
        self.rosbag_config_file_editor = QLineEdit("")
        self.rosbag_config_file_editor.setEnabled(False)

        # layout
        rosbag_layout = QGridLayout()
        rosbag_layout.addWidget(self.start_rosbag_recording_button,   0, 0, 1, 1)
        rosbag_layout.addWidget(self.stop_rosbag_recording_button,    0, 1, 1, 1)
        rosbag_layout.addWidget(rosbag_output_file_label,             1, 0, 1, 1)
        rosbag_layout.addWidget(self.rosbag_output_file_editor,       1, 1, 1, 1)
        rosbag_layout.addWidget(self.rosbag_config_file_button,       2, 0, 1, 1)
        rosbag_layout.addWidget(self.rosbag_config_file_editor,       2, 1, 1, 1)

        # widget layout
        self.setLayout(rosbag_layout)


        self.set_rosbag_recording(False)
        self.widget_initialized = True


    #---------------------
    # Qt Slots
    #
    #  NOTE: the decorator @pyqtSlot() is optional, but is required in some cases
    #        and has the advantage of reducing the amount of memory used and is slightly faster
    #
    #---------------------

    @pyqtSlot()
    def start_recording_clicked_callback(self):
        
        self.set_rosbag_recording(True)
        if self.widget_initialized:
            self.state_changed()
        
    @pyqtSlot()
    def stop_recording_clicked_callback(self):
        
        self.set_rosbag_recording(False)
        if self.widget_initialized:
            self.state_changed()

    @pyqtSlot()
    def config_file_clicked_callback(self):
        
        # display file dialog for user to select the config file
        config_file, _ = QFileDialog.getOpenFileName(self, "Select Rosbag Config File", self.default_rosbag_config_dir)
        # store user's selection
        self.rosbag_config_file_editor.setText(config_file)
        
        if self.widget_initialized:
            self.state_changed()


    ### Other Methods

    def set_rosbag_recording(self, enable_recording):
        
        if enable_recording:
            self.start_rosbag_recording_button.setEnabled(False)
            self.stop_rosbag_recording_button.setEnabled(True)
            self.start_rosbag_recording_button.setStyleSheet("")
            self.stop_rosbag_recording_button.setStyleSheet("background-color : #bc5148")

            self.rosbag_output_file_editor.setEnabled(False)
        else:
            self.start_rosbag_recording_button.setEnabled(True)
            self.stop_rosbag_recording_button.setEnabled(False)
            self.start_rosbag_recording_button.setStyleSheet("background-color : #85c88a")
            self.stop_rosbag_recording_button.setStyleSheet("")

            self.rosbag_output_file_editor.setEnabled(True)


    def is_rosbag_recording(self):

        if self.start_rosbag_recording_button.isEnabled():
            return False
        else:
            return True


    ### Widget Base Methods

    def get_state(self, settings: GUISettingsRequest):
        """
        Copy state information from this widget to corresponding fields of the 
        settings argument
        """

        # propagate to widget children
        settings = WidgetBase.get_state(self, settings)

        # rosbag recording
        settings.is_rosbag_recording = self.is_rosbag_recording()
        # rosbag output file
        settings.rosbag_output_file_prefix = self.rosbag_output_file_editor.text()
        # rosbag config file
        settings.rosbag_config_file = self.rosbag_config_file_editor.text()

        return settings


    def set_state(self, settings: GUISettingsResponse):
        """
        Set widget values to the argument settings; for this function return a boolean
        for whether the state changed or not (rather than calling the state changed function
        used for changes from GUI callbacks) so that the state changed function isn't called
        several times by different widgets for the same set of changes in case the settings
        argument includes changes for multiple different widgets all at once.

        Returns
            True:   a setting was changed
            False:  no setting changed (current settings already match the requested settings)
        """

        # propagate to widget children
        state_change = WidgetBase.set_state(self, settings)

        # rosbag recording
        if settings.is_rosbag_recording != self.is_rosbag_recording():
            self.set_rosbag_recording(settings.is_rosbag_recording)
            state_change = True

        # rosbag output file
        #  only update rosbag output file in GUI if a rosbag recording is in progress
        if settings.is_rosbag_recording:
            if settings.rosbag_output_file_prefix != self.rosbag_output_file_editor.text():
                self.rosbag_output_file_editor.setText(settings.rosbag_output_file_prefix)
                state_change = True

        # rosbag config file
        #  only update rosbag config file in GUI if a rosbag recording is in progress
        if settings.is_rosbag_recording:
            if settings.rosbag_config_file != self.rosbag_config_file_editor.text():
                self.rosbag_config_file_editor.setText(settings.rosbag_config_file)
                state_change = True

        # rosbag default config directory
        if settings.default_rosbag_config_dir != self.default_rosbag_config_dir:
            self.default_rosbag_config_dir = settings.default_rosbag_config_dir
            state_change = True

        return state_change