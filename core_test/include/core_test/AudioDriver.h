#ifndef AUDIO_DRIVER_H
#define AUDIO_DRIVER_H
#include <AL/alc.h>
#include <AL/al.h>
#include <ros/ros.h>
#include <core_test/DriverData.h>
#include <ctime>

class AudioDriver 
{

public:
    AudioDriver();
    ~AudioDriver() {};

    float frequency;
    time_t currTime;
    const char* wavFilename;

    ros::NodeHandle nh;

    void driverDataCallback(const core_test::DriverData& msg);

private:
    ALCcontext* context;
    ALCdevice* device;
    int createSoundSource(const char* wavFile);
    void updateSourceLocation(const int sourceID, float x, float y, float z);
    void updateListenerPosition(float x, float y, float z);
    void updateListenerOrientation(float x, float y, float z);
    
    char* loadWAV(const char* fn, int& chan, int& sampleRate, int& bps, int& size);
    bool isBigEndian();
    int convertToInt(char* buffer, int len);

    


};

#endif //AUDIO_DRIVER_H








//sample code
// ALCenum error;

    
//     //setting parameters for the listener
//     ALfloat listenerOri[] = {1.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1.0f};
//     alListener3f(AL_POSITION, 0, 0, 0);
//     alListener3f(AL_VELOCITY, 0, 0, 0);
//     alListenerfv(AL_ORIENTATION, listenerOri);

//     //creating a source note: ids are saved to an ALunsigned int and aren't interacted with directly
//     ALuint source;
//     alGenSources((ALuint)1, &source);
//     alSourcef(source, AL_PITCH, 1);
//     alSourcef(source, AL_GAIN, 1);
//     alSource3f(source, AL_POSITION, 1.0f, 0, 0);
//     alSource3f(source, AL_VELOCITY, 0, 0, 0);
//     alSourcei(source, AL_LOOPING, AL_FALSE);


//     int channel, sampleRate, bps, size;
//     char* data = loadWAV("beep.wav", channel, sampleRate, bps, size);
    

//     ALuint bufferId;
//     alGenBuffers(1, &bufferId);

//     //ALsizei size, freq;
//     ALenum format;
//     //ALvoid *data;
//     ALboolean loop = AL_FALSE;

//     if (channel == 1)
//     {
//         if (bps == 8)
//         {
//             format = AL_FORMAT_MONO8;
//         }
//         else {
//             format = AL_FORMAT_MONO16;
//         }
//     }
//     else {
//         if (bps == 8)
//         {
//             format = AL_FORMAT_STEREO8;
//         }
//         else {
//             format = AL_FORMAT_STEREO16;
//         }
//     }

//     //alutLoadWAVFile((ALbyte*)"beep.wav", &format, &data, &size, &freq, &loop);
//     alBufferData(bufferId, format, data, size, sampleRate);
//     error = alGetError();
//     if (error != AL_NO_ERROR)
//         ROS_WARN("ERROR IN BUFFERDATA");

//     alSourcei(source, AL_BUFFER, bufferId);
//      error = alGetError();
//     if (error != AL_NO_ERROR)
//         ROS_WARN("ERROR IN SOURCEI");
    
//     ALint source_state;
//     for (int i = 0; i < 2000; ++i){
//         alSourcePlay(source);
//         ROS_WARN("PLAYING SOUND!");
        
        
//         alGetSourcei(source, AL_SOURCE_STATE, &source_state);
        
//         while (source_state == AL_PLAYING) {
//             alGetSourcei(source, AL_SOURCE_STATE, &source_state);
//         }
//     }

//     // cleanup context
//     alDeleteSources(1, &source);
//     alDeleteBuffers(1, &bufferId);
//     device = alcGetContextsDevice(context);
//     alcMakeContextCurrent(NULL);
//     alcDestroyContext(context);
//     alcCloseDevice(device);