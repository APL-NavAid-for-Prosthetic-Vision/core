# Core SLAMR01

## Description
* Development of core platform for the system including main method, user interface, and integrtion code for various sub-systems

## System
* Development has been done on a Jetson AGX Xavier running the following L4T version:
    * R32 (release), REVISION: 3.1, GCID: 18186506, BOARD: t186ref, EABI: aarch64
* The system runs Ubuntu 18.04

## Jetson Xavier Setup

### Enable Bluetooth Audio
* Navigate to this file:
    * /lib/systemd/system/bluetooth.service.d/nv-bluetooth-service.conf
* Use a text editor to change this line ...
    * ExecStart=/usr/lib/bluetooth/bluetoothd -d --noplugin=audio,a2dp,avrcp
* ... to this: 
    * ExecStart=/usr/lib/bluetooth/bluetoothd -d 
* Enter these commands to update the apt-get package list and install the pulse audio package:
    * sudo apt-get update
    * sudo apt-get install pulseaudio-module-bluetooth
* Enter this command to reboot the Jetson device:
    * sudo reboot
* When the reboot is complete, pair and connect any Bluetooth headset.
* Source: https://docs.nvidia.com/jetson/l4t/index.html#page/Tegra%20Linux%20Driver%20Package%20Development%20Guide/hw_setup.html#wwpID0E0KN0HA 

### Ensure OpenAL is installed
* sudo apt-get install libopenal-dev

### Install Realsense from source
* Need to install from source because of Jetson architecture
    * https://confluence.xrcs.jhuapl.edu/confluence/display/SLAMR01/Installation+on+Nvidia+family+platforms%3A+Jetson
    * Note, I cloned the librealsense repo to ~/Software/librealsense
    * Note, I also had to add the realsense library to LD_LIBRARY_PATH
    * Add this to .bashrc
        export LD_LIBRARY_PATH=/usr/local/realsense2_2.41.0/lib:$LD_LIBRARY_PATH

### Install ROS from source
* In order to ensure that ROS works with Python 3, build it from source. Instructions to do so can be found here:
    * https://confluence.xrcs.jhuapl.edu/confluence/pages/viewpage.action?pageId=67534937
    * Note, I had runtime errors for cv2 in python.  
        * Create the file /etc/ld.so.conf.d/opencv.conf
        * Write /usr/local/opencv_v3.4.10/lib/ to file
        * sudo ld config -v

### Install Mycroft
* Set up pulseaudio
    * sudo apt install pulseaudio
    * sudo apt install pavucontrol
* Set default microphone and speaker
    * pactl list sinks short
    * pactl set-default-sink DESIRED-NUM
    * pactl list source short
    * pactl set-default-source DESIRED-NUM   
* Install mycroft-core
    * cd ~/Software
    * git clone https://github.com/MycroftAI/mycroft-core.git
    * cd mycroft-core
    * bash dev_setup.sh
        * run on master: Y
        * auto update: Y
        * build local mimic: N
        * add path in .profile: Y
        * auto check code-style: Y
    * Add the following to your .bashrc:
        * source ~/.profile_mycroft
* Set up python
    * NOTE: dev_setup.sh sets up a virtual environment to use mycroft with.  
        * This virtual environment did not work for me.
        * Set up system python to work with mycroft instead
    * pip3 install -r requirements/requirements.txt
    * pip3 install -r requirements/extra-audiobackend.txt
    * pip3 install -r requirements/extra-stt.txt
    * pip3 install -r requirements/extra-mark1.txt
    * pip3 install -r requirements/tests.txt
    * Add the following to your .bashrc
        * export PYTHONPATH="${PYTHONPATH}:MYCROFTCOREPATH"
        * where MYCROFTCOREPATH is the path of the in mycroft-core folder
        * For me, this was /home/slamr01jx/Software/mycroft-core
    * source .bashrc
    * Test mycroft python import
        * cd
        * python
        * >>> import mycroft
        * >>> quit()
        * cd Software/mycroft-core
* Set up mycroft device
    * Ensure you are connected to the internet
    * Edit start-mycroft.sh
        * Replace line 83: 
            * source ${VIRTUALENV_ROOT}/bin/activate
        * With 
            * echo "Using system python" # source ${VIRTUALENV_ROOT}/bin/activate
    * ./start-mycroft.sh debug
        * If command line states "Changing ownership of /opt/mycroft to user:" and asks for sudo password
            * Hit Ctrl+C: don't give it your sudo password
            * This causes some permission issue, not sure why
        * Mycroft voice output will not work yet
        * In the HISTORY log, mycroft lists instructions for setting up the device
            * Open browser, navigate to home.mycroft.ai
                * Create account
                * In top right, select menu button, navigate to devices
                * ADD DEVICE
                    * Enter pairing code in HISTORY log
                    * Enter device name (I used slamr01)
                    * Enter device location (I used Laurel, Maryland, US)
                    * Select Google Voice (Other options will not work)
                    * Select Wake Word (I used Hey Mycroft)
        * quit (Ctrl+C)
    * ./start-mycroft.sh restart all
    * ./stop-mycroft.sh
* Make sure mycroft works
    * ./start-mycroft.sh debug
        * If command line states "Changing ownership of /opt/mycroft to user:" and asks for sudo password
            * Hit Ctrl+C: don't give it your sudo password
            * This causes some permission issue, not sure why
    * Speak: "Hey Mycroft"
    * Wait for confirmation sound
    * Speak: "What's the weather like?"
    * Listen for response
    * quit (Ctrl+C)
    * ./stop-mycroft.sh

### Project Directory Structure
~~~
|-- slamr01_ws
    |-- build
    |-- devel
    |-- logs
    |-- src
        |-- core (https://bitbucket.xrcs.jhuapl.edu/projects/SLAMR01/repos/core/browse)
        |-- vr (https://bitbucket.xrcs.jhuapl.edu/projects/SLAMR01/repos/vr/browse)
        |-- navmap (https://bitbucket.xrcs.jhuapl.edu/projects/SLAMR01/repos/navmap/browse)
        |-- spatialsound (https://bitbucket.xrcs.jhuapl.edu/projects/SLAMR01/repos/spatialsound/browse)
        |-- voiceinterface (https://bitbucket.xrcs.jhuapl.edu/projects/SLAMR01/repos/voiceinterface/browse)
        |-- extern
            |-- realsense-ros (https://github.com/IntelRealSense/realsense-ros)
            |-- ddynamic_reconfigure (https://github.com/pal-robotics/ddynamic_reconfigure)
~~~

### Create project catkin workspace
* Create catkin workspace as usual
* sudo catkin config --init -DCMAKE_BUILD_TYPE=Release -DPYTHON_EXECUTABLE=/usr/bin/python3 --extend /opt/ros/melodic --blacklist audio_3D_ros2
* sudo catkin build

## Private Wifi Setup
* A 'PAU06 Panda Wireless Adapter' was provided to me
    * SSID: adhoctest
    * Password: oculusgo
* It just works

## Oculus Go Setup
* App Installation
    * Follow this guide
        * https://scriptable.com/blog/oculus-go-unity-setup-quick-start
        * Skip these steps since the .apk file is prebuilt
            * Step 3
            * Step 4
            * Step 10
            * Step 12-18
            * Step 20-22
        * After step 22, scroll down to “Installing a build from the command line” 
            * Follow those instructions to install the .apk file into the Oculus Go.  
            * apk file location:
                * https://bitbucket.xrcs.jhuapl.edu/projects/SLAMR01/repos/vr/browse/builds 
        * Restart the Oculus Go
        * Find the app on your Oculus Go in the Library, under Unknown Sources.
* Determine Oculus Go ip address
    * Ensure Jetson Xavier and Oculus Go are connected to the same wifi network (either adhoctest or home network)
    * In oculus app on your phone, hit settings
    * Hit Oculus Go device, note mac address under controller
    * In Jetson Xavier terminal, "arp -a"
    * Find ip address associated with Oculus Go mac address
* Test app
    * roslaunch core_test vr.launch oculus_ip_address:=insert_ip_address_here

## Mycroft Skill Setup
* in terminal, navigate to voiceinterface/voice_ui/skills
* ./install_skills.sh