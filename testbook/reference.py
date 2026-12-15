from .exceptions import (
    TestbookAttributeError,
    TestbookExecuteResultNotFoundError,
    TestbookRuntimeError,
    TestbookSerializeError,
)
from .translators import PythonTranslator
from .utils import random_varname


class TestbookObjectReference:
    def __init__(self, tb, name):
        self.tb = tb
        self.name: str = name

    @property
    def _type(self):
        return self.tb.value(f'type({self.name}).__name__')

    def __repr__(self):
        return repr(self.tb.value(f'repr({self.name})'))

    def __getattr__(self, name):
        if self.tb.value(f"hasattr({self.name}, '{name}')"):
            return TestbookObjectReference(self.tb, f'{self.name}.{name}')

        raise TestbookAttributeError(f"'{self._type}' object has no attribute {name}")

    def __eq__(self, rhs):
        return self.tb.value(f'{self.name} == {PythonTranslator.translate(rhs)}')

    def __len__(self):
        return self.tb.value(f'len({self.name})')

    def __iter__(self):
        iterobjectname = f'___iter_object_{random_varname()}'
        self.tb.inject(f"""
            {iterobjectname} = iter({self.name})
        """)
        return TestbookObjectReference(self.tb, iterobjectname)

    def __next__(self):
        try:
            return self.tb.value(f'next({self.name})')
        except TestbookRuntimeError as e:
            if e.eclass is StopIteration:
                raise StopIteration from None
            else:
                raise

    def __getitem__(self, key):
        try:
            return self.tb.value(
                f'{self.name}.__getitem__({PythonTranslator.translate(key)})'
            )
        except TestbookRuntimeError as e:
            if e.eclass is TypeError:
                raise TypeError(e.evalue) from e
            elif e.eclass is IndexError:
                raise IndexError(e.evalue) from e
            else:
                raise

    def __setitem__(self, key, value):
        try:
            return self.tb.inject(
                f'{self.name}[{PythonTranslator.translate(key)}] = {PythonTranslator.translate(value)}',
                pop=True,
            )
        except TestbookRuntimeError as e:
            if e.eclass is TypeError:
                raise TypeError(e.evalue) from e
            elif e.eclass is IndexError:
                raise IndexError(e.evalue) from e
            else:
                raise

    def __contains__(self, item):
        return self.tb.value(
            f'{self.name}.__contains__({PythonTranslator.translate(item)})'
        )

    def __call__(self, *args, **kwargs):
        code = self.tb._construct_call_code(self.name, args, kwargs)
        try:
            return self.tb.value(code)
        except TestbookExecuteResultNotFoundError:
            # No return value from function call
            pass
        except TestbookSerializeError as e:
            return TestbookObjectReference(self.tb, e.save_varname)

    def resolve(self):
        return self.tb.value(self.name)
