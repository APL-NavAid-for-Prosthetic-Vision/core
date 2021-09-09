# In order to get the inputs, run the argus node, gui node, and system gui node
# Adjust the window size and position until alignment is perfect
# Use the window size and position as the inputs
# Assumes 0 patient offset and 0 patient rotation
# WARNING: THIS ISN'T WORKING RIGHT NOW FOR SOME REASON, DON'T USE THIS

# Inputs
window_width = 258#286
window_height = 132#185
window_x = 225#212
window_y = 146#124

# Parameters
ntsc_pixel_w = 720
ntsc_pixel_h = 480
ntsc_fov_w = 49.0
ntsc_fov_h = 38.6
implant_fov_w = 17.9
implant_fov_h = 10.8

# Calculate correction values
ntsc_fov_w_correction = ntsc_pixel_w/window_width*implant_fov_w-ntsc_fov_w
ntsc_fov_h_correction = ntsc_pixel_h/window_height*implant_fov_h-ntsc_fov_h
implant_xoff_correction = (window_x-(ntsc_pixel_w-window_width)/2)/(ntsc_pixel_w/(ntsc_fov_w+ntsc_fov_w_correction))
implant_yoff_correction = (window_y-(ntsc_pixel_h-window_height)/2)/(ntsc_pixel_h/(ntsc_fov_h+ntsc_fov_h_correction))

# Print correction values
print(ntsc_fov_w_correction)
print(ntsc_fov_h_correction)
print(implant_xoff_correction)
print(implant_yoff_correction)
