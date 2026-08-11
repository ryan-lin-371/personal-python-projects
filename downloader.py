from __future__ import unicode_literals
import os
import re

from functools import partial

import tkinter as tk
from tkinter import ttk
import tkinter.filedialog

import yt_dlp

# very important names for sanity's sake
dirpath = os.path.dirname(os.path.abspath(__file__)) + "\\audio"
filename = "%(title)s.%(ext)s"

specifics = False

TYPES = [
    "mp4",
    "mp4 (Customized)",
    "webm",
    "mp3",
    "m4a",
    "Best",
    "Thumbnail"
]

audio_only = [
    "mp3",
    "m4a"
]

resolutions = [
    "2160",
    "1440",
    "1080",
    "720",
    "480",
    "360",
    "240",
    "144",
    "Best"
]

""" Example Links
    https://youtu.be/qM2tAkqDTYs
    https://www.youtube.com/watch?v=IY5Ug9gE7SQ
"""

copy_regex_web = re.compile("\?v=([\w\-]{11})")
copy_regex_share = re.compile("\/([\w\-]{11})")


# FUN STUFF

def my_hook(d):
    if d['status'] == 'finished':
        print('\nYou done did it! So proud! Post-processing now')

def get_id(url):
    if "youtube" not in url.lower() and "youtu.be" not in url.lower():
        return None
    if copy_regex_share.search(url):
        print("found a Share link")
        temporary_string = copy_regex_share.search(url).group()
        return temporary_string[1:]
    elif copy_regex_web.search(url):
        print("found a Web link")
        temporary_string = copy_regex_web.search(url).group()
        return temporary_string[3:]
    return None

def format_selector_audio(ctx, requested_format):
    formats = [f for f in ctx.get('formats') if f['acodec'] != 'none' and f['vcodec'] == 'none' and f['ext'] == 'm4a']
    selected_format = max(formats, key = lambda f: f['asr'])
    yield selected_format

def format_selector_video(ctx, requested_format, audio, download_quality):
    print(f"\n{requested_format} || {audio} || {download_quality}\n")
    
    formats = ctx.get('formats')[::-1]

    # sets selected video to the best video-only format. If it doesn't exist, something has gone horribly wrong
    selected_video = next(f for f in formats if f['vcodec'] != 'none' and f['acodec'] == 'none')
    selected_audio = None
    
    # This will only run if a video quality is chosen in the Specifications tab
    if download_quality.lower() != "best":
        try:
            selected_video = next(f for f in formats if 
                f['vcodec'] != 'none'
                and f['acodec'] == 'none'
                and f['ext'] == requested_format
                and f['format_note'].split('p')[0] == download_quality
            )
        except StopIteration:
            print("Could not find the requested resolution. Selecting next lowest")
            selected_video = next(f for f in formats if 
                f['vcodec'] != 'none'
                and f['acodec'] == 'none'
                and f['ext'] == requested_format
                and int(f['format_note'].split('p')[0]) < int(download_quality)
            )
    if audio:
        audio_ext = {'mp4': 'm4a', 'webm': 'webm'}[selected_video['ext']]
        selected_audio = next(f for f in formats if (f['acodec'] != 'none' and f['vcodec'] == 'none' and f['ext'] == audio_ext))
        yield {
            'format_id': f'{selected_video["format_id"]}+{selected_audio["format_id"]}',
            'ext': selected_video['ext'],
            'requested_formats': [selected_video, selected_audio],
            'protocol': f'{selected_video["protocol"]}+{selected_audio["protocol"]}'
        }
    else:
        yield selected_video

def start_download(url, filename, requested_format, audio, download_quality):
    try:
        #sets the initial download options
        if filename == "":
            filename = "%(title)s"
        download_options = {
            'progress_hooks': [my_hook],
            'outtmpl': os.path.join(dirpath, filename + ".%(ext)s")
        }
        
        id = get_id(url)
        if not id:
            print("Not a proper Youtube URL")
            return
        final_link = "https://youtu.be/" + id
        
        fixed_download_selector = partial(
            format_selector_video,
            requested_format=requested_format if not "customized" in requested_format.lower() else requested_format.split(" ")[0],
            audio=audio,
            download_quality=download_quality
        )

        if requested_format in audio_only:
            fixed_download_selector = partial(
                format_selector_audio,
                requested_format=requested_format
            )
            if requested_format != "m4a":
                download_options.update({
                    'postprocessors': [{
                        'key': 'FFmpegExtractAudio',
                        'preferredcodec': requested_format
                    }]
                })
            
        download_options.update({'format': fixed_download_selector})
        print(filename)
        print(download_options['outtmpl'])
        with yt_dlp.YoutubeDL(download_options) as ydl:
            ydl.download([final_link])
            #simulate_download = ydl.extract_info(url=final_link, download=False)
        
    except AttributeError as e:
        print(e)  

def select_directory():
    global dirpath
    dirpath = tkinter.filedialog.askdirectory()
    if dirpath == "":
        dirpath = os.path.dirname(os.path.abspath(__file__)) + "\\audio"
    path_label.configure(text=dirpath)
    path_label.update()

def toggle_specifications(*args):
    global specifics
    format_name = filetype_value.get()
    
    if "Customized" in format_name:
        specifics = True
        audio_label.config(state="active")
        audio_toggle.config(state="active")
        quality_label.config(state="active")
        quality_box.config(state="readonly")
    else:
        specifics = False
        audio_label.config(state="disabled")
        audio_toggle.config(state="disabled")
        quality_label.config(state="disabled")
        quality_box.config(state="disabled")
        
if __name__ == "__main__":
    window = tk.Tk()
    window.title("Dingo's Youtube Downloader")
    window.geometry("400x300")
    
    
    
    # Container for the URL and file type
    
    input_frame = ttk.LabelFrame(
        window,
        text="Information"
    )
    
    #box for the URL handling
    url_frame = ttk.Frame(input_frame)
    
    url_label = ttk.Label(
        url_frame,
        text = "URL: "
    )
    url_label.pack(side = tk.LEFT)
    url_value = ttk.Entry(url_frame, textvariable = "")
    
    url_value.pack(fill = tk.X, padx = (5,0))
    url_frame.pack(fill = tk.X, padx = 10)
    
    # file type selector
    
    filetype_frame = ttk.Frame(input_frame)
    
    filetype_label = ttk.Label(filetype_frame, text = "File Type: ")
    filetype_value = tk.StringVar(filetype_frame, value = "Best")
    filetype_selector = ttk.Combobox(filetype_frame, textvariable=filetype_value)
    filetype_selector["values"] = TYPES
    filetype_selector["state"] = "readonly"
    
    filetype_label.pack(side = tk.LEFT)
    filetype_selector.pack(side = tk.LEFT)
    
    filetype_frame.pack(fill = tk.X, padx = (10, 0), pady = (10,5))
    
    specification_frame = ttk.LabelFrame(
        input_frame,
        text = "Specifications"
    )
    
    # the stuff for the video quality
    
    quality_frame = ttk.Frame(specification_frame)
    quality_label = ttk.Label(quality_frame, text="Video Quality: ", state="disabled")
    quality_value = tk.StringVar(quality_frame, value="720")
    quality_box = ttk.Combobox(quality_frame, textvariable=quality_value, state="disabled")
    quality_box["values"] = resolutions
    
    quality_label.pack(side = tk.LEFT)
    quality_box.pack(side = tk.LEFT)
    quality_frame.pack(anchor = "center")
    
    #This is the audio stuff
    get_audio = tk.BooleanVar(value=True)
    audio_frame = ttk.Frame(specification_frame)
    audio_label = tk.Label(audio_frame, text="Audio?", state="disabled")
    audio_toggle = tk.Checkbutton(audio_frame, variable=get_audio, state="disabled")
    
    audio_label.pack(side = tk.LEFT)
    audio_toggle.pack(side = tk.LEFT)
    audio_frame.pack(anchor = "center")
    
    specification_frame.pack(fill = tk.X, padx = (10, 0), pady = (10,5))
    
    
    
    filetype_value.trace_add("write", toggle_specifications)
    
    input_frame.pack(fill = tk.X, padx = 10)
    
    # end of input Container
    
    # file location text
    
    info_frame = ttk.LabelFrame(
        window,
        text="Current Save Location"
    )
    
    path_label = ttk.Label(info_frame, text = dirpath)
    path_label.pack()
    
    directoryButton = ttk.Button(
        info_frame,
        text="Choose folder",
        command=lambda: select_directory()
    )
    directoryButton.pack(pady = (5,5))
    
    info_frame.pack(fill = tk.X, padx = 10)
    
    
    
    # file name and download button
    filename_frame = ttk.Frame(window)
    filename_label = ttk.Label(filename_frame, text = "Saving as (if empty, uses video title): ")
    filename_input = ttk.Entry(
        filename_frame,
        textvariable = "" # currentFilename
    )
    
    filename_label.pack(side = tk.LEFT)
    filename_input.pack()
    filename_frame.pack(fill = tk.X, padx = 10)
    
    downloadButton = ttk.Button(
        window,
        text="Download",
        command=lambda: start_download(
            url = url_value.get(),
            filename = filename_input.get(),
            requested_format = filetype_value.get().lower(),
            audio = get_audio.get() if specifics else True,
            download_quality = quality_value.get() if specifics else "best"
        )
    )
    downloadButton.pack(pady = (5,0))
    
    print(f"Forcing update to the thing\n\t{quality_box.cget('state')}\n\t{audio_toggle.cget('state')}\nVariables properly updated.")
    
    window.mainloop()