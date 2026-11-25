import argparse,time

rom='rom.gba'
debug=False
seed=int(time.time())

instructions={
  'rom':f'Defaults to "{rom}".',
  'seed':'Number or text to be used as RNG seed.',
  'debug':'If used, a testing-friendly ROM will be created.',
}

def parseseed(text):#random.seed('1') and random.seed(1) differ, so numbers must stay numbers
  try:
    return int(text)
  except ValueError:
    return text

def setup():
  global rom,debug,seed
  p=argparse.ArgumentParser()
  p.add_argument('--rom',default=rom,help=instructions['rom'])
  p.add_argument('--seed',default=seed,type=parseseed,help=instructions['seed'])
  p.add_argument('--debug',default=debug,action='store_true',help=instructions['debug'])
  p=vars(p.parse_args())
  rom=p['rom']
  debug=p['debug']
  seed=p['seed']

setup()
