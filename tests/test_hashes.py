'''
Generates and checks multiple ROMs to ensure stable hashes.

If generated ROMs were intentionally changed then:
* Delete the hashes-file
* Run this test to create new hashes and file

If a ROM is not present then the test is skipped.
'''
import os,pytest,hashlib

ROM='rom.gba'
HASHES=os.path.join('tests','hashes.txt')
COUNT=30

def hash(number):
  script=os.path.join('src','randomizer.py')
  os.system(f'python {script} --seed {number}')
  extensions=['gba','txt']
  files=[f'aros.{number}.{e}' for e in extensions]
  md5=''
  with open(files[0],'rb') as gba:
    md5=hashlib.file_digest(gba,'md5').hexdigest()
  for f in files:
    os.remove(f)
  return md5

def create():
  hashes=[hash(i) for i in range(0,COUNT)]
  print('\n'.join(hashes),file=open(HASHES,'w'))

@pytest.mark.skipif(not os.path.exists(ROM),reason='No ROM.')
def test_hashes():
  if not os.path.exists(HASHES):
    create()
    return
  hashes=[]
  with open(HASHES) as text:
    hashes=[l.strip() for l in text.readlines()]
  for i in range(0,COUNT):
    assert hashes.pop(0)==hash(i)
