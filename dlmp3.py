from pytubefix import YouTube
from pytubefix.cli import on_progress

url = input("url: ")

yt = YouTube(url, on_progress_callback=on_progress)
print(yt.title)

ys = yt.streams.get_audio_only()
ys.download()



# from google.colab import drive
# drive.mount('/content/drive')
# !cd "/content/drive/MyDrive")


# import google.colab import drive
# drive.mount('/content/gdrive')



