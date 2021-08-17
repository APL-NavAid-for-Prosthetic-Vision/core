#include "core_user_feedback/obstacle_announcer_node.h"


int main(int argc, char **argv)
{
    ros::init(argc, argv, "obstacle_announcer_node");
    ros::NodeHandle n("~"); //private node handle
    ObstacleAnnouncerNode announcer(&n);
    return 0;
}

ObstacleAnnouncerNode::ObstacleAnnouncerNode(ros::NodeHandle *nh_)
{
    // Get parameters
    std::string audio_topic;
    nh_->param<std::string>("audio_topic", audio_topic, "audio_position");
    std::string play_topic;
    nh_->param<std::string>("play_topic", play_topic, "play_topic");
    nh_->param<std::string>("frame", frame, "frame");
    std::string sounds_dir;
    nh_->param<std::string>("sounds_dir", sounds_dir, "sounds_dir");

    // Preload sounds
    for (const auto & entry : std::experimental::filesystem::directory_iterator(sounds_dir + "/objects"))
        std::cout << entry.path() << std::endl;

    // // Play sound
    // audio_source = new Wav3D();
    // audio_source->allocBuffer(this->buffer_2m, "/home/slamr01/slamr01_workspace/slamr01_ws/src/spatialsound/audio_3D/sounds/obstacle_2m.wav");
    // audio_source->allocBuffer(this->buffer_6m, "/home/slamr01/slamr01_workspace/slamr01_ws/src/spatialsound/audio_3D/sounds/obstacle_6m.wav");
    // audio_source->allocBuffer(this->buffer_10m, "/home/slamr01/slamr01_workspace/slamr01_ws/src/spatialsound/audio_3D/sounds/obstacle_10m.wav");
    // audio_source->setSourceBuffer(this->buffer_2m);

    // // Subscribe to sound point
    // ros::Subscriber sub = nh_->subscribe(audio_topic, 1, &ObstacleAnnouncerNode::poseArrayCallback, this);

    // // Spin
    // ros::Rate loop_rate(100);
    // while (ros::ok())
    // {
    //     ros::spinOnce();
    //     loop_rate.sleep();
    // }
}

ObstacleAnnouncerNode::~ObstacleAnnouncerNode()
{
    // alDeleteBuffers(1, &this->buffer_2m);
    // alDeleteBuffers(1, &this->buffer_6m);
    // alDeleteBuffers(1, &this->buffer_10m);
}

void 
ObstacleAnnouncerNode::obstaclesCallback(const core_user_feedback::Objects& msg)
{

    // // if no poses, return 
    // if (msg.poses.size() == 0)
    // {  
    //     prev_dists.clear();
    //     return;
    // }

    // // calculate distances
    // std::vector<double> dists;
    // double dist = 1e10;
    // double min_dist = 1e10;
    // double min_idx = -1;
    // geometry_msgs::Pose closest_pose;
    // for (int i = 0; i < msg.poses.size(); i++)
    // {

    //     // Transform to proper frame
    //     geometry_msgs::PoseStamped pose_in;
    //     geometry_msgs::PoseStamped pose;
    //     pose_in.header = msg.header;
    //     pose_in.pose = msg.poses.at(i);
    //     listener.transformPose(frame, pose_in, pose);

    //     double dist = pow(pose.pose.position.x, 2) + pow(pose.pose.position.y, 2);
    //     dists.push_back(dist); 
    //     if (dist < min_dist)
    //     {
    //         closest_pose = pose.pose;
    //         min_dist = dist;
    //         min_idx = i;
    //     }
    // } 

    // // detect events
    // if (min_idx > prev_dists.size()-1)
    // {
    //     if (dists.at(min_idx) < 10.0)
    //     {
    //         audio_source->setSourceBuffer(this->buffer_10m);
    //         audio_source->playSound(closest_pose.position.x, -closest_pose.position.y, closest_pose.position.z);
    //     }
    //     else if (dists.at(min_idx) < 6.0)
    //     {
    //         audio_source->setSourceBuffer(this->buffer_6m);
    //         audio_source->playSound(closest_pose.position.x, -closest_pose.position.y, closest_pose.position.z);
    //     }
    //     else if (dists.at(min_idx) < 2.0)
    //     {
    //         audio_source->setSourceBuffer(this->buffer_2m);
    //         audio_source->playSound(closest_pose.position.x, -closest_pose.position.y, closest_pose.position.z);
    //     }
    // }
    // else
    // {
    //     if (dists.at(min_idx) < 10.0 && prev_dists.at(min_idx) >= 10.0)
    //     {
    //         audio_source->setSourceBuffer(this->buffer_10m);
    //         audio_source->playSound(closest_pose.position.x, -closest_pose.position.y, closest_pose.position.z);
    //     }
    //     else if (dists.at(min_idx) < 6.0 && prev_dists.at(min_idx) >= 6.0)
    //     {
    //         audio_source->setSourceBuffer(this->buffer_6m);
    //         audio_source->playSound(closest_pose.position.x, -closest_pose.position.y, closest_pose.position.z);
    //     }
    //     else if (dists.at(min_idx) < 2.0 && prev_dists.at(min_idx) >= 2.0)
    //     {
    //         audio_source->setSourceBuffer(this->buffer_2m);
    //         audio_source->playSound(closest_pose.position.x, -closest_pose.position.y, closest_pose.position.z);
    //     }   
    // }


    // prev_dists = dists;
}