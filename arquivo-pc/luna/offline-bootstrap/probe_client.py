"""Run an isolated Flash dependency test using local copies of the SWFs."""
import run

original = run.load_resources

def resources():
    result = original()
    result['/entry.swf'] = run.BASE / 'analysis/probe/entry.swf'
    for name in ['naruto.core', 'naruto.include', 'naruto.ui', 'naruto.exui', 'RegisterUI-code', 'RegisterUI-art', 'RegisterUI']:
        result[f'/probe/{name}.swf'] = run.BASE / 'analysis/normalized' / (name + '.swf')
    return result

run.load_resources = resources
if __name__ == '__main__':
    run.main()
