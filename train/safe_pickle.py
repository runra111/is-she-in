"""Load a downloaded DataFrame pickle with an allow-list, so the file cannot run code."""
from pandas.compat.pickle_compat import Unpickler
OK = {('builtins', 'slice'), ('_codecs', 'encode'), ('datetime', 'timezone'), ('datetime', 'timedelta'), ('datetime', 'datetime'), ('datetime', 'date'), ('datetime', 'time'), ('copyreg', '_reconstructor'), ('builtins', 'object'), ('pytz', '_UTC'), ('decimal', 'Decimal')}
class Safe(Unpickler):
    def find_class(self, m, n):
        good = (m, n) in OK or (m.startswith(('pandas.core.', 'pandas._libs.')) and n[:1].isupper() or n in ('new_block', '_unpickle_block', '__newobj__', '_unpickle_timestamp', '_unpickle', '_new_DatetimeIndex', '_new_Index', '_unpickle_manager', '__pyx_unpickle_NDArrayBacked', '_unpickle_datetimelike')) and m.startswith('pandas') or (m.startswith('numpy') and n in ('_reconstruct', 'ndarray', 'dtype', 'scalar', '_frombuffer'))
        if not good: raise ValueError(f'blocked {m}.{n}')
        return super().find_class(m, n)
def load(path):
    with open(path, 'rb') as f: return Safe(f).load()
