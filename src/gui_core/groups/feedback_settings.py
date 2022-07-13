# pyqt modules
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWidgets import *

from widget_base import WidgetBase
from core.srv import GUISettingsRequest


class FeedbackSettingsGroup(WidgetBase, QGroupBox):
    
    def __init__(self, parent):

        WidgetBase.__init__(self, parent)
        QGroupBox.__init__(self)
        #QGroupBox.__init__(self, "Feedback Settings")

        self.build_widget()


    def build_widget(self):

        # initialized variable prevents sending GUI state changes for value initialization
        # while building GUI
        self.widget_initialized = False

        # visual settings
        # enable
        self.visual_enable_checkbox = QCheckBox("Feedback Enable")        
        self.visual_enable_checkbox.clicked.connect(self.gui_state_changed)
        self.visual_enable_checkbox.setChecked(True)
        # mode
        self.visual_modes = [            
            'Argus',
            'Obstacle',
            'Landmark',
            'Depth',
            'Passthrough'
        ]
        visual_mode_label = QLabel("Feedback Mode: ")
        self.visual_mode_combo = QComboBox()
        self.visual_mode_combo.insertItems(0, self.visual_modes)
        self.visual_mode_combo.currentIndexChanged.connect(self.gui_state_changed)
        self.visual_mode_combo.setCurrentIndex(0)
        visual_mode_layout = QHBoxLayout()
        visual_mode_layout.addWidget(visual_mode_label)
        visual_mode_layout.addWidget(self.visual_mode_combo)
        visual_mode_group = QGroupBox()
        visual_mode_group.setLayout(visual_mode_layout)
        # foreground intensity
        foreground_intensity_label = QLabel("Foreground Intensity:")
        self.foreground_intensity_spinbox = QSpinBox()
        self.foreground_intensity_spinbox.setKeyboardTracking(False)
        self.foreground_intensity_spinbox.valueChanged.connect(self.gui_state_changed)
        self.foreground_intensity_spinbox.setMaximum(255)
        self.foreground_intensity_spinbox.setValue(255)
        foreground_intensity_layout = QHBoxLayout()
        foreground_intensity_layout.addWidget(foreground_intensity_label)
        foreground_intensity_layout.addWidget(self.foreground_intensity_spinbox)
        foreground_intensity_group = QGroupBox()
        foreground_intensity_group.setLayout(foreground_intensity_layout)     
        # background intensity
        background_intensity_label = QLabel("Background Intensity:")
        self.background_intensity_spinbox = QSpinBox()
        self.background_intensity_spinbox.setKeyboardTracking(False)
        self.background_intensity_spinbox.valueChanged.connect(self.gui_state_changed)
        self.background_intensity_spinbox.setMaximum(255)
        self.background_intensity_spinbox.setValue(13)
        background_intensity_layout = QHBoxLayout()
        background_intensity_layout.addWidget(background_intensity_label)
        background_intensity_layout.addWidget(self.background_intensity_spinbox)
        background_intensity_group = QGroupBox()
        background_intensity_group.setLayout(background_intensity_layout)
        # landmark size
        landmark_size_label = QLabel("Landmark Size:")
        self.landmark_size_spinbox = QSpinBox()
        self.landmark_size_spinbox.setKeyboardTracking(False)
        self.landmark_size_spinbox.valueChanged.connect(self.gui_state_changed)
        self.landmark_size_spinbox.setMaximum(3.)
        self.landmark_size_spinbox.setMinimum(1.)
        self.landmark_size_spinbox.setSingleStep(1.)
        self.landmark_size_spinbox.setValue(1.)
        landmark_size_layout = QHBoxLayout()
        landmark_size_layout.addWidget(landmark_size_label)
        landmark_size_layout.addWidget(self.landmark_size_spinbox)
        landmark_size_group = QGroupBox()
        landmark_size_group.setLayout(landmark_size_layout)
        # blink target
        self.blink_enable_checkbox = QCheckBox("Blink Enable")
        self.blink_enable_checkbox.clicked.connect(self.gui_state_changed)
        self.blink_enable_checkbox.setChecked(False)
        # blink rate
        blink_rate_label = QLabel("Blink Rate (Hz):")
        self.blink_rate_dspinbox = QDoubleSpinBox()
        self.blink_rate_dspinbox.setKeyboardTracking(False)
        self.blink_rate_dspinbox.valueChanged.connect(self.gui_state_changed)
        self.blink_rate_dspinbox.setRange(0., 5.)
        self.blink_rate_dspinbox.setSingleStep(0.1)
        self.blink_rate_dspinbox.setValue(0.)
        blink_rate_layout = QHBoxLayout()
        blink_rate_layout.addWidget(blink_rate_label)
        blink_rate_layout.addWidget(self.blink_rate_dspinbox)
        blink_rate_group = QGroupBox()
        blink_rate_group.setLayout(blink_rate_layout)
        # max depth
        max_depth_label = QLabel("Max Depth (m):")
        self.max_depth_dspinbox = QDoubleSpinBox()
        self.max_depth_dspinbox.setKeyboardTracking(False)
        self.max_depth_dspinbox.valueChanged.connect(self.gui_state_changed)
        self.max_depth_dspinbox.setRange(1., 20.)
        self.max_depth_dspinbox.setSingleStep(0.1)
        self.max_depth_dspinbox.setValue(5.)
        max_depth_layout = QHBoxLayout()
        max_depth_layout.addWidget(max_depth_label)
        max_depth_layout.addWidget(self.max_depth_dspinbox)
        max_depth_group = QGroupBox()
        max_depth_group.setLayout(max_depth_layout)        
        # layout
        visual_layout = QGridLayout()
        visual_layout.addWidget(self.visual_enable_checkbox, 0, 0, 1, 1)
        visual_layout.addWidget(visual_mode_group, 0, 1, 1, 1)
        visual_layout.addWidget(foreground_intensity_group, 0, 2, 1, 1)
        visual_layout.addWidget(background_intensity_group, 0, 3, 1, 1)
        visual_layout.addWidget(self.blink_enable_checkbox, 1, 0, 1, 1)
        visual_layout.addWidget(blink_rate_group, 1, 1, 1, 1)
        visual_layout.addWidget(landmark_size_group, 1, 2, 1, 1)
        visual_layout.addWidget(max_depth_group, 1, 3, 1, 1)
        visual_group = QGroupBox("Vision")
        visual_group.setLayout(visual_layout)

        # haptic settings
        # enable
        self.haptic_enable_checkbox = QCheckBox("Feedback Enable")
        self.haptic_enable_checkbox.clicked.connect(self.gui_state_changed)
        self.haptic_enable_checkbox.setChecked(True)
        # mode
        self.haptic_modes = [            
            'Path',
            'Landmark',
        ]
        haptic_mode_label = QLabel("Feedback Mode: ")
        self.haptic_mode_combo = QComboBox()
        self.haptic_mode_combo.insertItems(0, self.haptic_modes)
        self.haptic_mode_combo.currentIndexChanged.connect(self.gui_state_changed)
        self.haptic_mode_combo.setCurrentIndex(0)
        haptic_mode_layout = QHBoxLayout()
        haptic_mode_layout.addWidget(haptic_mode_label)
        haptic_mode_layout.addWidget(self.haptic_mode_combo)
        haptic_mode_group = QGroupBox()
        haptic_mode_group.setLayout(haptic_mode_layout)
        # pulse rate
        pulse_rate_label = QLabel("Pulse Rate (Hz):")
        self.pulse_rate_qspinbox = QDoubleSpinBox()
        self.pulse_rate_qspinbox.valueChanged.connect(self.gui_state_changed)
        self.pulse_rate_qspinbox.setRange(0., 10.)
        self.pulse_rate_qspinbox.setSingleStep(0.1)
        self.pulse_rate_qspinbox.setValue(6.)
        pulse_rate_layout = QHBoxLayout()
        pulse_rate_layout.addWidget(pulse_rate_label)
        pulse_rate_layout.addWidget(self.pulse_rate_qspinbox)
        pulse_rate_group = QGroupBox()
        pulse_rate_group.setLayout(pulse_rate_layout)
        # invert-y
        self.haptic_invert_y_checkbox = QCheckBox("Invert Y")
        self.haptic_invert_y_checkbox.clicked.connect(self.gui_state_changed)
        self.haptic_invert_y_checkbox.setChecked(True)
        # layout
        haptic_layout = QGridLayout()
        haptic_layout.addWidget(self.haptic_enable_checkbox, 0, 0, 1, 1)
        haptic_layout.addWidget(haptic_mode_group, 0, 1, 1, 1)
        haptic_layout.addWidget(self.haptic_invert_y_checkbox, 0, 2, 1, 1)
        haptic_layout.addWidget(pulse_rate_group, 0, 3, 1, 1)
        haptic_group = QGroupBox("Haptic")
        haptic_group.setLayout(haptic_layout)

        # audio settings
        # enable
        self.audio_enable_checkbox = QCheckBox("Feedback Enable")
        self.audio_enable_checkbox.clicked.connect(self.gui_state_changed)
        self.audio_enable_checkbox.setChecked(True)
        # mode
        self.audio_modes = [            
            'Obstacle',
            'Landmark',
        ]
        audio_mode_label = QLabel("Feedback Mode: ")
        self.audio_mode_combo = QComboBox()
        self.audio_mode_combo.insertItems(0, self.audio_modes)
        self.audio_mode_combo.currentIndexChanged.connect(self.gui_state_changed)    
        self.audio_mode_combo.setCurrentIndex(0)
        audio_mode_layout = QHBoxLayout()
        audio_mode_layout.addWidget(audio_mode_label)
        audio_mode_layout.addWidget(self.audio_mode_combo)
        audio_mode_group = QGroupBox()
        audio_mode_group.setLayout(audio_mode_layout)      
        # distance threshold
        audio_distance_threshold_label = QLabel("Distance Threshold (m): ")
        self.audio_distance_threshold_qspinbox = QDoubleSpinBox()
        self.audio_distance_threshold_qspinbox.valueChanged.connect(self.gui_state_changed)
        self.audio_distance_threshold_qspinbox.setRange(0., 30.)
        self.audio_distance_threshold_qspinbox.setSingleStep(1.)
        self.audio_distance_threshold_qspinbox.setValue(1.)        
        audio_distance_threshold_layout = QHBoxLayout()
        audio_distance_threshold_layout.addWidget(audio_distance_threshold_label)
        audio_distance_threshold_layout.addWidget(self.audio_distance_threshold_qspinbox)
        audio_distance_threshold_group = QGroupBox()
        audio_distance_threshold_group.setLayout(audio_distance_threshold_layout)
        # speech period
        speech_period_label = QLabel("Speech Period (s):")
        self.speech_period_qspinbox = QDoubleSpinBox()
        self.speech_period_qspinbox.valueChanged.connect(self.gui_state_changed)
        self.speech_period_qspinbox.setRange(0., 10.)
        self.speech_period_qspinbox.setSingleStep(1.)
        self.speech_period_qspinbox.setValue(1.)
        speech_period_layout = QHBoxLayout()
        speech_period_layout.addWidget(speech_period_label)
        speech_period_layout.addWidget(self.speech_period_qspinbox)
        speech_period_group = QGroupBox()
        speech_period_group.setLayout(speech_period_layout)
        # layout
        audio_layout = QGridLayout()
        audio_layout.addWidget(self.audio_enable_checkbox, 0, 0, 1, 1)
        audio_layout.addWidget(audio_mode_group, 0, 1, 1, 1)
        audio_layout.addWidget(audio_distance_threshold_group, 0, 2, 1, 1)
        audio_layout.addWidget(speech_period_group, 0, 3, 1, 1)
        audio_group = QGroupBox("Audio")
        audio_group.setLayout(audio_layout)

        # widget layout
        widget_layout = QVBoxLayout()
        widget_layout.addWidget(visual_group)
        widget_layout.addWidget(haptic_group)
        widget_layout.addWidget(audio_group)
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
        if self.visual_enable_checkbox.isChecked():
            settings.visual_enable = True
        else:
            settings.visual_enable = False
        # mode
        if self.visual_mode_combo.currentText() == "Argus":
            settings.visual_mode = "Argus"
        elif self.visual_mode_combo.currentText() == "Obstacle":
            settings.visual_mode = "Obstacle"
        elif self.visual_mode_combo.currentText() == "Landmark":
            settings.visual_mode = "Landmark"
        elif self.visual_mode_combo.currentText() == "Depth":
            settings.visual_mode = "Depth"            
        elif self.visual_mode_combo.currentText() == "Passthrough":
            settings.visual_mode = "Passthrough"
        else: assert(False)
        # foreground intensity
        settings.visual_foreground_intensity = self.foreground_intensity_spinbox.value()
        # background intensity
        settings.visual_background_intensity = self.background_intensity_spinbox.value()
        # blink enable
        if self.blink_enable_checkbox.isChecked():
            settings.visual_blink_enable = True
        else:
            settings.visual_blink_enable = False
        # blink rate
        settings.visual_blink_rate = self.blink_rate_dspinbox.value()
        # landmark size
        settings.visual_landmark_size = self.landmark_size_spinbox.value()
        # max deth
        settings.visual_max_depth = self.max_depth_dspinbox.value()

        # haptic
        # enable
        if self.haptic_enable_checkbox.isChecked():
            settings.haptic_enable = True
        else:
            settings.haptic_enable = False
        # mode
        if self.haptic_mode_combo.currentText() == "Path":
            settings.haptic_mode = "Path"
        elif self.haptic_mode_combo.currentText() == "Landmark":
            settings.haptic_mode = "Landmark"     
        else: assert(False)
        # pulse rate
        settings.haptic_pulse_rate = self.pulse_rate_qspinbox.value()
        # inverted-y
        if self.haptic_invert_y_checkbox.isChecked():
            settings.haptic_invert_y = True
        else:
            settings.haptic_invert_y = False

        # audio
        # enable
        if self.audio_enable_checkbox.isChecked():
            settings.audio_enable = True
        else:
            settings.audio_enable = False
        # mode
        if self.audio_mode_combo.currentText() == "Obstacle":
            settings.audio_mode = "Obstacle"
        elif self.audio_mode_combo.currentText() == "Landmark":
            settings.audio_mode = "Landmark"     
        else: assert(False)
        # distance threshold
        settings.audio_distance_threshold = self.audio_distance_threshold_qspinbox.value()
        # speech period
        settings.audio_speech_period = self.speech_period_qspinbox.value()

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
        if settings.visual_enable and not self.visual_enable_checkbox.isChecked():
            self.visual_enable_checkbox.setChecked(True)
            state_change = True
        elif not settings.visual_enable and self.visual_enable_checkbox.isChecked():
            self.visual_enable_checkbox.setChecked(False)
            state_change = True
        # mode
        if settings.visual_mode == "Argus" and self.visual_mode_combo.currentText() != "Argus":
            self.visual_mode_combo.setCurrentText("Argus")
            state_change = True        
        elif settings.visual_mode == "Obstacle" and self.visual_mode_combo.currentText() != "Obstacle":
            self.visual_mode_combo.setCurrentText("Obstacle")
            state_change = True
        elif settings.visual_mode == "Landmark" and self.visual_mode_combo.currentText() != "Landmark":
            self.visual_mode_combo.setCurrentText("Landmark")
            state_change = True
        elif settings.visual_mode == "Depth" and self.visual_mode_combo.currentText() != "Depth":
            self.visual_mode_combo.setCurrentText("Depth")
            state_change = True
        elif settings.visual_mode == "Passthrough" and self.visual_mode_combo.currentText() != "Passthrough":
            self.visual_mode_combo.setCurrentText("Passthrough")
            state_change = True
        # foreground intensity
        if settings.visual_foreground_intensity != self.foreground_intensity_spinbox.value():
            self.foreground_intensity_spinbox.setValue(settings.visual_foreground_intensity)
            state_change = True
        # background intensity
        if settings.visual_background_intensity != self.background_intensity_spinbox.value():
            self.background_intensity_spinbox.setValue(settings.visual_background_intensity)
            state_change = True
        # blink enable
        if settings.visual_blink_enable and not self.blink_enable_checkbox.isChecked():
            self.blink_enable_checkbox.setChecked(True)
            state_change = True
        elif not settings.visual_blink_enable and self.blink_enable_checkbox.isChecked():
            self.blink_enable_checkbox.setChecked(False)
            state_change = True
        # blink rate
        if settings.visual_blink_rate != self.blink_rate_dspinbox.value():
            self.blink_rate_dspinbox.setValue(settings.visual_blink_rate)
            state_change = True
        # landmark size
        if settings.visual_landmark_size != self.landmark_size_spinbox.value():
            self.landmark_size_spinbox.setValue(settings.visual_landmark_size)
            state_change = True
        # max depth
        if settings.visual_max_depth != self.max_depth_dspinbox.value():
            self.max_depth_dspinbox.setValue(settings.visual_max_depth)
            state_change = True

        # haptic
        # enable
        if settings.haptic_enable and not self.haptic_enable_checkbox.isChecked():
            self.haptic_enable_checkbox.setChecked(True)
            state_change = True
        elif not settings.haptic_enable and self.haptic_enable_checkbox.isChecked():
            self.haptic_enable_checkbox.setChecked(False)
            state_change = True
        # mode
        if settings.haptic_mode == "Path" and self.haptic_mode_combo.currentText() != "Path":
            self.haptic_mode_combo.setCurrentText("Path")
            state_change = True        
        elif settings.haptic_mode == "Landmark" and self.haptic_mode_combo.currentText() != "Landmark":
            self.haptic_mode_combo.setCurrentText("Landmark")
            state_change = True
        # pulse rate
        if settings.haptic_pulse_rate != self.pulse_rate_qspinbox.value():
            self.pulse_rate_qspinbox.setValue(settings.haptic_pulse_rate)
            state_change = True
        # invert-y
        if settings.haptic_invert_y and not self.haptic_invert_y_checkbox.isChecked():
            self.haptic_invert_y_checkbox.setChecked(True)
            state_change = True
        elif not settings.haptic_invert_y and self.haptic_invert_y_checkbox.isChecked():
            self.haptic_invert_y_checkbox.setChecked(False)
            state_change = True

        # audio
        # enable
        if settings.audio_enable and not self.audio_enable_checkbox.isChecked():
            self.audio_enable_checkbox.setChecked(True)
            state_change = True
        elif not settings.audio_enable and self.audio_enable_checkbox.isChecked():
            self.audio_enable_checkbox.setChecked(False)
            state_change = True
        # mode
        if settings.audio_mode == "Obstacle" and self.audio_mode_combo.currentText() != "Obstacle":
            self.audio_mode_combo.setCurrentText("Obstacle")
            state_change = True        
        elif settings.audio_mode == "Landmark" and self.audio_mode_combo.currentText() != "Landmark":
            self.audio_mode_combo.setCurrentText("Landmark")
            state_change = True
        # distance threshold
        if settings.audio_distance_threshold != self.audio_distance_threshold_qspinbox.value():
            self.audio_distance_threshold_qspinbox.setValue(settings.audio_distance_threshold)
            state_change = True
        # speech period
        if settings.audio_speech_period != self.speech_period_qspinbox.value():
            self.speech_period_qspinbox.setValue(settings.audio_speech_period)
            state_change = True

        return state_change


    #---------------------
    # Qt Slots
    #
    #  NOTE: the decorator @pyqtSlot() is optional, but is required in some cases
    #        and has the advantage of reducing the amount of memory used and is slightly faster
    #
    #---------------------

    @pyqtSlot()
    def gui_state_changed(self):
        if self.widget_initialized:
            self.state_changed()
