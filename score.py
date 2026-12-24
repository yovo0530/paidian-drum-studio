from pathlib import Path
from functools import lru_cache
from dataclasses import dataclass
from PIL import Image, ImageFont, ImageDraw, ImageFilter
import numpy as np, json, math, os, sys
BASE=Path(__file__).resolve().parent/'曲库'
W,H=1920,1080
FPS=60
TOP=116
RH=236
LEFT=112
SCORE_WIDTH=1768
SR=48000
@dataclass
class Measure:
    number:int
    row:int
    l:int
    r:int
    beats:list
    restindex:int=0
    restcount:int=0
    def x(self,pos):
        j=min(3, int(pos))
        return round(self.beats[j]+(self.beats[j+1]-self.beats[j])*(pos-j))

class Chart:
    def screen(self,measure):
        line=self.map[max(1,measure)].row
        base=min(line,len(self.rows)-4)
        return list(range(base,base+4))
    def enters_row(self,m):
        if m<=1:return False
        line=self.map[m].row
        return self.rows[line][0]==m and line<=len(self.rows)-4
    def row_offset(self,m,beat):
        # Finish the current system before it leaves the viewport. During the
        # transition the new system moves from slot 2 into slot 1 with its cursor.
        if not self.enters_row(m):return 0
        span=1 if self.bpm<=90 else 2 if self.bpm>=150 else 1.5
        t=min(1,max(0,beat/span))
        return round(RH*(1-t*t*(3-2*t)))


