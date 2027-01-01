import os,sys,zlib; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')); from af import *
L=read(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','examples','learn.af'),encoding='utf8').read(),trail=1<<22); L.start('live'); L.go(); print(sys.platform,'fingerprint of a grown mind',hex(zlib.crc32(bytes(L.m)+bytes(L.trail)[:4*L.r.tr])))
