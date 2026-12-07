from tkinter import *

window = Tk()
window.title("CSV to OT2-script")
window.geometry("300x200")

Label(window, text="Path to input CSV").grid(row=0)
e1 = Entry(window).grid(row=0, column=1)

Label(window, text="Path to output directory").grid(row=1)
e2 = Entry(window).grid(row=1, column=1)

def download():
    # function to read e1 csv into existing script and download this version
    # to the dir in e2a
    print("Hello")
    
button = Button(
    window, text="Download script", command = download).grid(row=2)


mainloop()
