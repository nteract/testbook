import pytest
from nbformat.v4 import new_code_cell

from ..exceptions import TestbookRuntimeError
from ..testbook import testbook


@pytest.fixture(scope='module')
def tb():
    with testbook('testbook/tests/resources/patch.ipynb', execute=True) as tb:
        yield tb


class TestPatch:
    def test_execute_with_patch(self, notebook_factory):
        nb = notebook_factory([new_code_cell('result = int()')])
        with testbook(nb, execute=False) as tb:
            with tb.patch('__main__.int', return_value=42) as mock_int:
                tb.execute()
                mock_int.assert_called_once()
            assert tb.value('int()') == 0
        assert len(nb.cells) == 1

    @pytest.mark.parametrize(
        ('target', 'func'), [('os.listdir', 'listdir'), ('os.popen', 'get_branch')]
    )
    def test_patch_basic(self, target, func, tb):
        with tb.patch(target) as mock_obj:
            tb.ref(func)()
            mock_obj.assert_called_once()

    @pytest.mark.parametrize(
        ('target', 'func'), [('os.listdir', 'listdir'), ('os.popen', 'get_branch')]
    )
    def test_patch_raises_error(self, target, func, tb):
        tb.inject(f'original = {target}', pop=True)
        with pytest.raises(TestbookRuntimeError), tb.patch(target) as mock_obj:
            mock_obj.assert_called_once()
        assert tb.value(f'{target} is original')

    def test_patch_return_value(self, tb):
        with tb.patch('os.listdir', return_value=['file1', 'file2']) as mock_listdir:
            assert tb.ref('listdir')() == ['file1', 'file2']
            mock_listdir.assert_called_once()


class TestPatchDict:
    def test_execute_with_patch_dict(self, notebook_factory):
        nb = notebook_factory([new_code_cell("result = settings['key']")])
        with testbook(nb, execute=False) as tb:
            tb.inject("settings = {'key': 'original'}", pop=True)
            with tb.patch_dict('__main__.settings', {'key': 'patched'}):
                tb.execute()
                assert tb.value('result') == 'patched'
            assert tb.value("settings['key']") == 'original'
        assert len(nb.cells) == 1

    @pytest.mark.parametrize(
        ('in_dict', 'values'),
        [('os.environ', {'PATH': '/usr/bin'})],
    )
    def test_patch_dict(self, in_dict, values, tb):
        with tb.patch_dict(in_dict, values, clear=True):
            assert tb.ref(in_dict) == values
