# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

from widget_base import WidgetBase
from core.srv import GUISettingsRequest


class RosbagControl(WidgetBase, QGroupBox):
    
    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Rosbag Recording")

        self.build_widget()


    def build_widget(self):

        # initialized variable prevents sending GUI state changes for value initialization
        # while building GUI
        self.widget_initialized = False

        # Rosbag Recording
        # start recording button
        self.start_rosbag_recording_button = QPushButton("Start Recording")
        self.start_rosbag_recording_button.clicked.connect(self.start_recording_clicked_callback)
        # stop recording button
        self.stop_rosbag_recording_button = QPushButton("Stop Recording")
        self.stop_rosbag_recording_button.clicked.connect(self.stop_recording_clicked_callback)
        self.set_rosbag_recording(False)

        # rosbag file name
        rosbag_file_name = QLabel("Rosbag File Name")
        self.file_name_editor = QLineEdit("")

        # rosbag config file name
        rosbag_config_file_name = QLabel("Rosbag Config File Name")

        # self.config_file_name_options = []
        # self.config_file_name_combo = QComboBox()
        # self.config_file_name_combo.insertItems(0, self.config_file_name_options)
        # self.config_file_name_combo.currentIndexChanged.connect(self.config_file_name_combo_cb)
        # self.config_file_name_combo.setCurrentIndex(0)

        # layout
        rosbag_layout = QGridLayout()
        rosbag_layout.addWidget(self.start_rosbag_recording_button,   0, 0, 1, 1)
        rosbag_layout.addWidget(self.stop_rosbag_recording_button,    0, 1, 1, 1)
        rosbag_layout.addWidget(rosbag_file_name,                     1, 0, 1, 1)
        rosbag_layout.addWidget(self.file_name_editor,                1, 1, 1, 1)
        rosbag_layout.addWidget(rosbag_config_file_name,              2, 0, 1, 1)

        # widget layout
        self.setLayout(rosbag_layout)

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

    # @pyqtSlot()
    # def config_file_name_combo_cb(self):
    #     if self.widget_initialized:
    #         self.state_changed()

    ### Other Methods

    def set_rosbag_recording(self, enable_recording):
        
        if enable_recording:
            self.start_rosbag_recording_button.setEnabled(False)
            self.stop_rosbag_recording_button.setEnabled(True)
            self.start_rosbag_recording_button.setStyleSheet("")
            self.stop_rosbag_recording_button.setStyleSheet("background-color : #bc5148")
        else:
            self.start_rosbag_recording_button.setEnabled(True)
            self.stop_rosbag_recording_button.setEnabled(False)
            self.start_rosbag_recording_button.setStyleSheet("background-color : #85c88a")
            self.stop_rosbag_recording_button.setStyleSheet("")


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
        settings.rosbag_file_name = self.file_name_editor.text()

        return settings


    def set_state(self, settings: GUISettingsRequest):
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
        
        self.file_name_editor.setText(settings.rosbag_file_name)


        # # check / update if there new config file options available
        # if len(settings.rosbag_config_file_name_available) != self.config_file_name_options.count():
        #     # add

        # check / update 
        # if settings.rosbag_config_file_name != self.config_file_name_combo[self.config_file_name_combo.currentIndex()]:
        #     index = self.config_file_name_combo.index(settings.rosbag_config_file_name)
        #     self.config_file_name_combo.setCurrentIndex(index)
            
        #     state_change = True

        return state_change