#include <ros/ros.h>
#include <core_test/AudioDriver.h>
#include <AL/al.h>
#include <AL/alc.h>
#include <AL/alut.h>
#include <stdio.h>
#include <iostream>
#include <fstream>
#include <cstring>
#include <unistd.h>
#include <stdio.h>
#include <core_test/DriverData.h>
#include <time.h>

bool AudioDriver::isBigEndian()
{
    int a = 1;
    return !((char*)&a)[0];
}

int AudioDriver::convertToInt(char* buffer, int len)
{
    int a = 0;
    if (!isBigEndian())
        for (int i = 0; i<len; i++)
            ((char*)&a)[i] = buffer[i];
    else
        for (int i = 0; i<len; i++)
            ((char*)&a)[3 - i] = buffer[i];
    return a;
}

char* AudioDriver::loadWAV(const char* fn, int& chan, int& sampleRate, int& bps, int& size)
{
    char buffer[4];
    std::ifstream in(fn, std::ios::binary);
    in.read(buffer, 4);
    if (strncmp(buffer, "RIFF", 4) != 0)
    {
        std::cout << "this is not a valid WAVE file" << std::endl;
        return NULL;
    }
    in.read(buffer, 4);
    in.read(buffer, 4);      //WAVE
    in.read(buffer, 4);      //fmt
    in.read(buffer, 4);      //16
    in.read(buffer, 2);      //1
    in.read(buffer, 2);
    chan = convertToInt(buffer, 2);
    in.read(buffer, 4);
    sampleRate = convertToInt(buffer, 4);
    in.read(buffer, 4);
    in.read(buffer, 2);
    in.read(buffer, 2);
    bps = convertToInt(buffer, 2);
    in.read(buffer, 4);      //data
    in.read(buffer, 4);
    size = convertToInt(buffer, 4);
    char* data = new char[size];
    in.read(data, size);
    return data;
}

int AudioDriver::createSoundSource(const char* wavFile){
    
    ALCenum error;
    ALuint sourceID;
    alGenSources((ALuint)1, &sourceID);
    alSourcef(sourceID, AL_PITCH, 1);
    alSourcef(sourceID, AL_GAIN, 1);
    alSource3f(sourceID, AL_POSITION, 1.0f, 0, 0);
    alSource3f(sourceID, AL_VELOCITY, 0, 0, 0);
    alSourcei(sourceID, AL_LOOPING, AL_FALSE);

    int channel;
    int sampleRate;
    int bps;
    int size;

    char* data = loadWAV(wavFile, channel, sampleRate, bps, size);
    ALuint bufferID;
    alGenBuffers(1, &bufferID);

    //ALsizei size, freq;
    ALenum format;
    //ALvoid *data;
    ALboolean loop = AL_FALSE;

    if (channel == 1)
    {
        if (bps == 8)
        {
            format = AL_FORMAT_MONO8;
        }
        else {
            format = AL_FORMAT_MONO16;
        }
    }
    else {
        if (bps == 8)
        {
            format = AL_FORMAT_STEREO8;
        }
        else {
            format = AL_FORMAT_STEREO16;
        }
    }

    //alutLoadWAVFile((ALbyte*)"beep.wav", &format, &data, &size, &freq, &loop);
    alBufferData(bufferID, format, data, size, sampleRate);
    error = alGetError();
    if (error != AL_NO_ERROR)
        ROS_WARN("ERROR IN BUFFERDATA");

    alSourcei(sourceID, AL_BUFFER, bufferID);
     error = alGetError();
    if (error != AL_NO_ERROR)
        ROS_WARN("ERROR IN SOURCEI");

    return sourceID;

}

void AudioDriver::updateSourceLocation(const int sourceID, float x, float y, float z){
    alSource3f(sourceID, AL_POSITION, x, y, z);
}
void AudioDriver::updateListenerPosition(float x, float y, float z){
    alListener3f(AL_POSITION, x, y, z);
}
void AudioDriver::updateListenerOrientation(float x, float y, float z){
    ALfloat listenerOri[] = {x, y, z, 0.0f, 0.0f, 1.0f};
    alListenerfv(AL_ORIENTATION, listenerOri);
}

AudioDriver::AudioDriver()
{
    
    nh = ros::NodeHandle("audio_driver");
    device = alcOpenDevice(NULL);
    time(&currTime);    
    frequency = 2;
    if(!device){
        ROS_WARN("Driver NOT INITIALISED!");
    }

    context = alcCreateContext(device, NULL);
    if (!alcMakeContextCurrent(context))
    {
        ROS_WARN("Failed to make context current!");
    }
    
    nh.subscribe("/landmark_driver_node/driver_data", 1,
                        &AudioDriver::driverDataCallback,
                        this);
    

}

void AudioDriver::driverDataCallback(const core_test::DriverData& msg){
    
    
    ROS_WARN("RECEIVED DATA!");


}


int main(int argc, char **argv)
{
    
    ros::init(argc, argv, "audio_driver_node");
    AudioDriver ad;
    ros::spin();
}
