# CORE_FEEDBACK

## Description
Contains source code for user feedback

## Classes
* UserFeedback: Main class for user feedback. 
    * Inputs are fed in (i.e. objects, goals, command signals)
    * Feedback signals are produced (i.e. audio, visual, haptics)
    * Each input modality has its own class, which specifies how to map to feedback signals
    * This class provides logic for combining input modalities 
* FeedbackCommand, FeedbackGoal, FeedbackObjects
    * Each specifies how to map the input to a feedback signal
* ImplantCrop
    * Provides functions for cropping images given implant parameters
    * Provides functions for converting between 3d points and pixel poses
* VisualProcessing
    * Converts an image input into objects (to be used as input for UserFeedback)
    * Performs various processing, such as ground removal and noise reduction
** TTSEngine, TTSGoogle, TTSPyttsx3
    * Perform text to speech
    * TTSEngine is an abstract superclass
    * TTSGoogle and TTSPyttsx3 are subclassses utilizing different tts engines 