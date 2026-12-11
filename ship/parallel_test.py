from fastcore.parallel import parallel
from datetime import datetime
import os,random,time

def print_time(i):
    time.sleep(random.random()/1000)
    print(i, os.getpid(), datetime.now())

if __name__ == "__main__": parallel(print_time, range(5), n_workers=2, pause=0.25)
