# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

from widget_base import WidgetBase
from core.srv import GUISettingsRequest

#List of possible settings:
#odom update rate
#enable/disable haptics
#enable/disable visual
#enable/disable audio
#haptics update rate
#haptics vert/horiz fov

#feedback update rate
#userfeedback/visual size (1x1 2x2 3x3)
#userfeedback/visual background gray level
#userfeedback/visual brightness
#userfeedback/visual 


class FeedbackSettingsGroup(WidgetBase, QGroupBox):
    
    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self, "Feedback Settings")

        self.build_widget()


    def build_widget(self):

        # initialized variable prevents sending GUI state changes for value initialization
        # while building GUI
        self.widget_initialized = False

        # visual settings
        # visual enable        
        visual_enable_label = QLabel("Visual: ")
        self.visual_enable_radio = QRadioButton("Enable")
        self.visual_disable_radio = QRadioButton("Disable")
        self.visual_enable_radio.clicked.connect(self.visual_enable_clicked)
        self.visual_disable_radio.clicked.connect(self.visual_disable_clicked)
        self.visual_enable_radio.setChecked(True)
        visual_enable_layout = QHBoxLayout()
        visual_enable_layout.addWidget(visual_enable_label)
        visual_enable_layout.addWidget(self.visual_enable_radio)
        visual_enable_layout.addWidget(self.visual_disable_radio)
        visual_enable_group = QGroupBox()
        visual_enable_group.setLayout(visual_enable_layout)
        # visual mode
        self.visual_mode_label = QLabel("Mode: ")
        self.visual_mode_landmark_radio = QRadioButton("Landmark")
        self.visual_mode_landmark_radio.clicked.connect(self.visual_mode_landmark_clicked)
        self.visual_mode_landmark_radio.setChecked(True)
        visual_mode_layout = QHBoxLayout()
        visual_mode_layout.addWidget(self.visual_mode_label)
        visual_mode_layout.addWidget(self.visual_mode_landmark_radio)
        visual_mode_group = QGroupBox()
        visual_mode_group.setLayout(visual_mode_layout)
        # target size
        target_size_label = QLabel("Target Size:")
        self.target_size_spinbox = QSpinBox()
        self.target_size_spinbox.setKeyboardTracking(False)
        self.target_size_spinbox.valueChanged.connect(self.gui_state_changed)
        self.target_size_spinbox.setMaximum(3.)
        self.target_size_spinbox.setMinimum(1.)
        self.target_size_spinbox.setSingleStep(1.)
        self.target_size_spinbox.setValue(1.)
        target_size_layout = QHBoxLayout()
        target_size_layout.addWidget(target_size_label)
        target_size_layout.addWidget(self.target_size_spinbox)
        target_size_group = QGroupBox()
        target_size_group.setLayout(target_size_layout)
        # foreground intensity
        foreground_intensity_label = QLabel("Foreground Intensity:")
        self.foreground_intensity_spinbox = QSpinBox()
        self.foreground_intensity_spinbox.setKeyboardTracking(False)
        self.foreground_intensity_spinbox.valueChanged.connect(self.gui_state_changed)
        self.foreground_intensity_spinbox.setMaximum(255)
        self.foreground_intensity_spinbox.setValue(255)
        # background intensity
        visual_background_intensity_label = QLabel("Background Intensity:")
        self.background_intensity_spinbox = QSpinBox()
        self.background_intensity_spinbox.setKeyboardTracking(False)
        self.background_intensity_spinbox.valueChanged.connect(self.gui_state_changed)
        self.background_intensity_spinbox.setMaximum(255)
        self.background_intensity_spinbox.setValue(13)
        # blink rate
        visual_blink_rate_label = QLabel("Blink Rate (Hz):")
        self.visual_blink_rate_dspinbox = QDoubleSpinBox()
        self.visual_blink_rate_dspinbox.setKeyboardTracking(False)
        self.visual_blink_rate_dspinbox.valueChanged.connect(self.gui_state_changed)
        self.visual_blink_rate_dspinbox.setRange(0., 5.)
        self.visual_blink_rate_dspinbox.setSingleStep(0.1)
        self.visual_blink_rate_dspinbox.setValue(0.)
        # group layout
        visual_layout = QGridLayout()
        visual_layout.addWidget(visual_enable_group, 0, 0, 1, 3)
        visual_layout.addWidget(visual_mode_group, 1, 0, 1, 3)
        visual_layout.addWidget(target_size_group, 2, 0, 1, 3)
        visual_layout.addWidget(foreground_intensity_label, 3, 0, 1, 1)
        visual_layout.addWidget(self.foreground_intensity_spinbox, 3, 1, 1, 2)
        visual_layout.addWidget(visual_background_intensity_label, 4, 0, 1, 1)
        visual_layout.addWidget(self.background_intensity_spinbox, 4, 1, 1, 2)
        visual_layout.addWidget(visual_blink_rate_label, 5, 0, 1, 1)
        visual_layout.addWidget(self.visual_blink_rate_dspinbox, 5, 1, 1, 2)
        visual_group = QGroupBox("Visual")
        visual_group.setLayout(visual_layout)

        # haptic settings
        # haptics enable
        haptics_enable_label = QLabel("Haptics: ")
        self.haptics_enable_radio = QRadioButton("Enable")
        self.haptics_disable_radio = QRadioButton("Disable")
        self.haptics_enable_radio.clicked.connect(self.haptics_enable_clicked)
        self.haptics_disable_radio.clicked.connect(self.haptics_disable_clicked)
        self.haptics_enable_radio.setChecked(True)
        haptics_enable_layout = QHBoxLayout()
        haptics_enable_layout.addWidget(haptics_enable_label)
        haptics_enable_layout.addWidget(self.haptics_enable_radio)
        haptics_enable_layout.addWidget(self.haptics_disable_radio)
        haptics_enable_group = QGroupBox()
        haptics_enable_group.setLayout(haptics_enable_layout)
        # haptics mode
        haptics_mode_label = QLabel("Mode: ")
        self.haptics_mode_landmark_radio = QRadioButton("Landmark")
        self.haptics_mode_path_radio = QRadioButton("Path")
        self.haptics_mode_landmark_radio.clicked.connect(self.haptic_mode_landmark_clicked)
        self.haptics_mode_path_radio.clicked.connect(self.haptic_mode_path_clicked)
        self.haptics_mode_landmark_radio.setChecked(True)
        haptics_mode_layout = QHBoxLayout()
        haptics_mode_layout.addWidget(haptics_mode_label)
        haptics_mode_layout.addWidget(self.haptics_mode_landmark_radio)
        haptics_mode_layout.addWidget(self.haptics_mode_path_radio)
        haptics_mode_group = QGroupBox()
        haptics_mode_group.setLayout(haptics_mode_layout)
        # update rate
        haptics_update_label = QLabel("Update Rate (Hz):")
        self.haptics_update_qspinbox = QDoubleSpinBox()
        self.haptics_update_qspinbox.valueChanged.connect(self.gui_state_changed)
        self.haptics_update_qspinbox.setRange(0., 10.)
        self.haptics_update_qspinbox.setSingleStep(0.1)
        self.haptics_update_qspinbox.setValue(6.)
        # inverted-y
        haptic_invert_y_label = QLabel("Invert Y:")
        self.haptic_invert_y_enable_radio = QRadioButton("Enable")
        self.haptic_invert_y_disable_radio = QRadioButton("Disable")
        self.haptic_invert_y_enable_radio.clicked.connect(self.haptic_invert_y_enable_clicked)
        self.haptic_invert_y_disable_radio.clicked.connect(self.haptic_invert_y_disable_clicked)        
        self.haptic_invert_y_disable_radio.setChecked(True) 
        haptic_invert_y_layout = QHBoxLayout()
        haptic_invert_y_layout.addWidget(haptic_invert_y_label)
        haptic_invert_y_layout.addWidget(self.haptic_invert_y_enable_radio)
        haptic_invert_y_layout.addWidget(self.haptic_invert_y_disable_radio)
        haptic_invert_y_group = QGroupBox()
        haptic_invert_y_group.setLayout(haptic_invert_y_layout)        
        # group layout
        haptics_layout = QGridLayout()
        haptics_layout.addWidget(haptics_enable_group, 0, 0, 1, 3)
        haptics_layout.addWidget(haptics_mode_group, 1, 0, 1, 3)     
        haptics_layout.addWidget(haptic_invert_y_group, 2, 0, 1, 3)
        haptics_layout.addWidget(haptics_update_label, 3, 0, 1, 1)
        haptics_layout.addWidget(self.haptics_update_qspinbox, 3, 1, 1, 2)
        haptics_group = QGroupBox("Haptics")
        haptics_group.setLayout(haptics_layout)

        # audio settings
        # audio enable
        audio_enable_label = QLabel("Audio: ")
        self.audio_enable_radio = QRadioButton("Enable")
        self.audio_disable_radio = QRadioButton("Disable")
        self.audio_enable_radio.clicked.connect(self.audio_enable_clicked)
        self.audio_disable_radio.clicked.connect(self.audio_disable_clicked)
        self.audio_enable_radio.setChecked(True)
        audio_enable_layout = QHBoxLayout()
        audio_enable_layout.addWidget(audio_enable_label)
        audio_enable_layout.addWidget(self.audio_enable_radio)
        audio_enable_layout.addWidget(self.audio_disable_radio)
        audio_enable_group = QGroupBox()
        audio_enable_group.setLayout(audio_enable_layout)
        # audio mode
        self.audio_mode_label = QLabel("Mode: ")
        self.audio_mode_landmark_radio = QRadioButton("Landmark")
        self.audio_mode_landmark_radio.clicked.connect(self.audio_mode_landmark_clicked)
        self.audio_mode_landmark_radio.setChecked(True)
        audio_mode_layout = QHBoxLayout()
        audio_mode_layout.addWidget(self.audio_mode_label)
        audio_mode_layout.addWidget(self.audio_mode_landmark_radio)
        audio_mode_group = QGroupBox()
        audio_mode_group.setLayout(audio_mode_layout)              
        # distance threshold
        audio_distance_threshold_label = QLabel("Distance Threshold (m): ")
        self.audio_distance_threshold_qspinbox = QDoubleSpinBox()
        self.audio_distance_threshold_qspinbox.valueChanged.connect(self.gui_state_changed)
        self.audio_distance_threshold_qspinbox.setRange(0., 30.)
        self.audio_distance_threshold_qspinbox.setSingleStep(1.)
        self.audio_distance_threshold_qspinbox.setValue(1.)        
        # speech period
        speech_period_label = QLabel("Speech Period (s):")
        self.speech_period_qspinbox = QDoubleSpinBox()
        self.speech_period_qspinbox.valueChanged.connect(self.gui_state_changed)
        self.speech_period_qspinbox.setRange(0., 10.)
        self.speech_period_qspinbox.setSingleStep(1.)
        self.speech_period_qspinbox.setValue(1.)
        # group layout
        audio_layout = QGridLayout()
        audio_layout.addWidget(audio_enable_group, 0, 0, 1, 3)
        audio_layout.addWidget(audio_mode_group, 1, 0, 1, 3)
        audio_layout.addWidget(audio_distance_threshold_label, 2, 0, 1, 1)
        audio_layout.addWidget(self.audio_distance_threshold_qspinbox, 2, 1, 1, 2)
        audio_layout.addWidget(speech_period_label, 3, 0, 1, 1)
        audio_layout.addWidget(self.speech_period_qspinbox, 3, 1, 1, 2)
        audio_group = QGroupBox("Audio")
        audio_group.setLayout(audio_layout)

        # widget layout
        widget_layout = QGridLayout()
        widget_layout.addWidget(visual_group, 0, 0, 1, 1)
        widget_layout.addWidget(haptics_group, 1, 0, 1, 1)
        widget_layout.addWidget(audio_group, 2, 0, 1, 1)
        self.setLayout(widget_layout)

        self.widget_initialized = True


    def get_state(self, settings: GUISettingsRequest):
        """
        Copy state information from this widget to corresponding fields of the 
        settings argument
        """

        # propagate to widget children
        settings = WidgetBase.get_state(self, settings)

        # visual
        # enable
        if self.visual_enable_radio.isChecked():
            settings.enable_visual_feedback = True
        elif self.visual_disable_radio.isChecked():
            settings.enable_visual_feedback = False     
        else: assert (False)
        # mode
        if self.visual_mode_landmark_radio.isChecked():
            settings.visual_mode = "Landmark"
        else: assert(False)        
        # target size
        settings.visual_landmark_size = self.target_size_spinbox.value()
        # foreground intensity
        settings.visual_intensity = self.foreground_intensity_spinbox.value()
        # background intensity
        settings.visual_background = self.background_intensity_spinbox.value()
        # blink rate
        settings.visual_blink_rate = self.visual_blink_rate_dspinbox.value()

        # haptics
        # enable
        if self.haptics_enable_radio.isChecked():
            settings.enable_haptic_feedback = True
        elif self.haptics_disable_radio.isChecked():
            settings.enable_haptic_feedback = False     
        else: assert (False)            
        # mode
        if self.haptics_mode_landmark_radio.isChecked():
            settings.haptic_mode = "Landmark"
        elif self.haptics_mode_path_radio.isChecked():
            settings.haptic_mode = "Path"
        else: assert(False)
        # update rate
        settings.haptic_update_rate = self.haptics_update_qspinbox.value()
        # inverted-y
        if self.haptic_invert_y_enable_radio.isChecked():
            settings.haptic_invert_y = True
        elif self.haptic_invert_y_disable_radio.isChecked():
            settings.haptic_invert_y = False
        else: assert(False)

        # audio
        # enable
        if self.audio_enable_radio.isChecked():
            settings.enable_audio_feedback = True
        elif self.audio_disable_radio.isChecked():
            settings.enable_audio_feedback = False     
        else: assert (False)            
        # mode
        if self.audio_mode_landmark_radio.isChecked():
            settings.audio_mode = "Landmark"
        else: assert(False)
        # distance threshold
        settings.landmark_dist_thresh = self.audio_distance_threshold_qspinbox.value()
        # speech period
        settings.speech_period = self.speech_period_qspinbox.value()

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
        
        # visual
        # enable
        if settings.enable_visual_feedback and not self.visual_enable_radio.isChecked():
            self.visual_enable_radio.setChecked(True)
            self.visual_disable_radio.setChecked(False)
            state_change = True
        elif not settings.enable_visual_feedback and not self.visual_disable_radio.isChecked():
            self.visual_enable_radio.setChecked(False)
            self.visual_disable_radio.setChecked(True)
            state_change = True
        # mode
        if settings.visual_mode == "Landmark" and not self.visual_mode_landmark_radio.isChecked():
            self.visual_mode_landmark_radio.setChecked(True)
            state_change = True
        # target size
        if settings.visual_landmark_size != self.target_size_spinbox.value():
            self.target_size_spinbox.setValue(settings.visual_landmark_size)
            state_change = True
        # foreground intensity
        if settings.visual_intensity != self.foreground_intensity_spinbox.value():
            self.foreground_intensity_spinbox.setValue(settings.visual_intensity)
            state_change = True
        # background intensity
        if settings.visual_background != self.background_intensity_spinbox.value():
            self.background_intensity_spinbox.setValue(settings.visual_background)
            state_change = True
        # blink rate
        if settings.visual_blink_rate != self.visual_blink_rate_dspinbox.value():
            self.visual_blink_rate_dspinbox.setValue(settings.visual_blink_rate)
            state_change = True

        # haptics
        # enable
        if settings.enable_haptic_feedback and not self.haptics_enable_radio.isChecked():
             self.haptics_enable_radio.setChecked(True)
             self.haptics_disable_radio.setChecked(False)
             state_change = True
        if not settings.enable_haptic_feedback and not self.haptics_disable_radio.isChecked():
             self.haptics_enable_radio.setChecked(False)
             self.haptics_disable_radio.setChecked(True)
             state_change = True
        # mode
        if settings.haptic_mode == "Landmark" and not self.haptics_mode_landmark_radio.isChecked():
            self.haptics_mode_landmark_radio.setChecked(True)
            self.haptics_mode_path_radio.setChecked(False)
            state_change = True
        if settings.haptic_mode == "Path" and not self.haptics_mode_path_radio.isChecked():
            self.haptics_mode_landmark_radio.setChecked(False)
            self.haptics_mode_path_radio.setChecked(True)
            state_change = True
        # update rate
        if settings.haptic_update_rate != self.haptics_update_qspinbox.value():
            self.haptics_update_qspinbox.setValue(settings.haptic_update_rate)
            state_change = True
        # inverted-y
        if settings.haptic_invert_y and not self.haptic_invert_y_enable_radio.isChecked():
            self.haptic_invert_y_enable_radio.setChecked(True)
            self.haptic_invert_y_disable_radio.setChecked(False)
            settings.haptic_invert_y = True
            state_change = True
        elif not settings.haptic_invert_y and not self.haptic_invert_y_disable_radio.isChecked():
            self.haptic_invert_y_enable_radio.setChecked(False)
            self.haptic_invert_y_disable_radio.setChecked(True)
            state_change = True

        # audio
        # enable
        if settings.enable_audio_feedback and not self.audio_enable_radio.isChecked():
             self.audio_enable_radio.setChecked(True)
             self.audio_disable_radio.setChecked(False)
             state_change = True
        if not settings.enable_audio_feedback and not self.audio_disable_radio.isChecked():
             self.audio_enable_radio.setChecked(False)
             self.audio_disable_radio.setChecked(True)
             state_change = True
        # mode
        if settings.audio_mode == "Landmark" and not self.audio_mode_landmark_radio.isChecked():
            self.audio_mode_landmark_radio.setChecked(True)
            state_change = True
        # distance threshold
        if settings.landmark_dist_thresh != self.audio_distance_threshold_qspinbox.value():
            self.audio_distance_threshold_qspinbox.setValue(settings.landmark_dist_thresh)
            state_change = True
        # speech period
        if settings.speech_period != self.speech_period_qspinbox.value():
            self.speech_period_qspinbox.setValue(settings.speech_period)
            state_change = True

        return state_change


    # GUi Callbacks

    def visual_enable_clicked(self):
        if self.widget_initialized and self.visual_enable_radio.isChecked():
            self.state_changed()

    def visual_disable_clicked(self):
        if self.widget_initialized and self.visual_disable_radio.isChecked():
            self.state_changed()
    
    def visual_mode_landmark_clicked(self):
        if self.widget_initialized and self.visual_mode_landmark_radio.isChecked():
            self.state_changed()       

    def haptics_enable_clicked(self):
        if self.widget_initialized and self.haptics_enable_radio.isChecked():
            self.state_changed()

    def haptics_disable_clicked(self):
        if self.widget_initialized and self.haptics_disable_radio.isChecked():
            self.state_changed()

    def haptic_mode_landmark_clicked(self):
        if self.widget_initialized and self.haptics_mode_landmark_radio.isChecked():
            self.state_changed()

    def haptic_mode_path_clicked(self):
        if self.widget_initialized and self.haptics_mode_path_radio.isChecked():
            self.state_changed()

    def haptic_invert_y_enable_clicked(self):
        if self.widget_initialized and self.haptic_invert_y_enable_radio.isChecked():
            self.state_changed()

    def haptic_invert_y_disable_clicked(self):
        if self.widget_initialized and self.haptic_invert_y_disable_radio.isChecked():
            self.state_changed()

    def audio_enable_clicked(self):
        if self.widget_initialized and self.audio_enable_radio.isChecked():
            self.state_changed()

    def audio_disable_clicked(self):
        if self.widget_initialized and self.audio_disable_radio.isChecked():
            self.state_changed()

    def audio_mode_landmark_clicked(self):
        if self.widget_initialized and self.audio_mode_landmark_radio.isChecked():
            self.state_changed()

    def gui_state_changed(self):
        if self.widget_initialized:
            self.state_changed()
