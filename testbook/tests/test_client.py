import glob
import os
import sys
import tempfile
from textwrap import dedent

import pytest
from jupyter_client.manager import AsyncKernelManager

from ..client import TestbookNotebookClient
from ..exceptions import (
    TestbookCellTagNotFoundError,
    TestbookExecuteResultNotFoundError,
)
from ..testbook import testbook


@pytest.fixture(scope='module')
def notebook():
    with testbook('testbook/tests/resources/inject.ipynb', execute=True) as tb:
        yield tb


@pytest.mark.parametrize(('cell_index_args', 'expected_result'), [(2, 2), ('hello', 1)])
def test_cell_index(cell_index_args, expected_result, notebook):
    assert notebook._cell_index(cell_index_args) == expected_result


@pytest.mark.parametrize(
    ('cell_index_args', 'expected_error'),
    [([1, 2, 3], TypeError), ('non-existent-tag', TestbookCellTagNotFoundError)],
)
def test_cell_index_raises_error(cell_index_args, expected_error, notebook):
    with pytest.raises(expected_error):
        notebook._cell_index(cell_index_args)


@pytest.mark.parametrize(
    ('var_name', 'expected_result'),
    [
        ('sample_dict', {'foo': 'bar'}),
        ('sample_list', ['foo', 'bar']),
        ('sample_list + ["hello world"]', ['foo', 'bar', 'hello world']),
        ('sample_int', 42),
        ('sample_int * 2', 84),
        ('sample_str', 'hello world'),
        ('sample_str + " foo"', 'hello world foo'),
    ],
)
def test_value(var_name, expected_result, notebook):
    assert notebook.value(var_name) == expected_result


@pytest.mark.parametrize('code', [('sample_int *= 2'), ('print(sample_int)'), ('')])
def test_value_raises_error(code, notebook):
    with pytest.raises(TestbookExecuteResultNotFoundError):
        notebook.value(code)


@pytest.mark.parametrize(
    ('cell', 'expected_result'),
    [
        (
            {
                'cell_type': 'code',
                'execution_count': 9,
                'metadata': {},
                'outputs': [
                    {
                        'name': 'stdout',
                        'output_type': 'stream',
                        'text': 'hello world\nfoo\nbar\n',
                    }
                ],
            },
            """
            hello world
            foo
            bar
            """,
        ),
        (
            {'cell_type': 'code', 'execution_count': 9, 'metadata': {}, 'outputs': []},
            '',
        ),
    ],
)
def test_output_text(cell, expected_result):
    assert TestbookNotebookClient._output_text(cell) == dedent(expected_result).strip()


@pytest.mark.parametrize(
    'cell', [{}, {'cell_type': 'markdown', 'metadata': {}, 'source': ['# Hello']}]
)
def test_output_text_raises_error(cell):
    with pytest.raises(ValueError, match='must be a code cell'):
        assert TestbookNotebookClient._output_text(cell)


def test_cell_execute_result_index(notebook_factory):
    nb = notebook_factory()
    with testbook(nb, execute='test') as tb:
        assert tb.cell_execute_result(1) == [{'text/plain': '22'}]
        assert tb.cell_execute_result(2) == [{'text/plain': 'text'}]


def test_cell_execute_result_tag(notebook_factory):
    nb = notebook_factory()
    with testbook(nb, execute='test') as tb:
        assert tb.cell_execute_result('test') == [{'text/plain': '22'}]
        assert tb.cell_execute_result('dummy-outputs') == [{'text/plain': 'text'}]


def test_cell_execute_result_indexerror(notebook_factory):
    nb = notebook_factory([])
    with testbook(nb) as tb, pytest.raises(IndexError):
        tb.cell_execute_result(1)


def test_cell_execute_result_tagnotfound(notebook_factory):
    nb = notebook_factory([])
    with testbook(nb) as tb, pytest.raises(TestbookCellTagNotFoundError):
        tb.cell_execute_result('test')


ipc_only = pytest.mark.skipif(
    sys.platform == 'win32', reason='testbook uses tcp on Windows'
)


@pytest.mark.skipif(sys.platform != 'win32', reason='Windows only')
def test_transport_defaults_to_tcp_on_windows(notebook_factory):
    with testbook(notebook_factory([])) as tb:
        assert tb.km.transport == 'tcp'


@ipc_only
def test_transport_defaults_to_ipc(notebook_factory, capfd):
    with testbook(notebook_factory([])) as tb:
        assert tb.km.transport == 'ipc'
        assert tb.value('1 + 1') == 2

    assert 'Kernel is running over TCP' not in capfd.readouterr().err


@ipc_only
def test_ipc_sockets_are_removed_with_the_kernel(
    notebook_factory, tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)

    with testbook(notebook_factory([])) as tb:
        address = tb.km.ip
        assert os.path.dirname(address) == tempfile.gettempdir()
        assert len(glob.glob(f'{address}-*')) == 5

    assert glob.glob(f'{address}-*') == []
    assert os.listdir(tmp_path) == []


def test_kernel_starts_in_another_directory(notebook_factory, tmp_path):
    resources = {'metadata': {'path': str(tmp_path)}}

    with testbook(notebook_factory([]), resources=resources, startup_timeout=20) as tb:
        tb.inject('import os')
        assert os.path.samefile(tb.value('os.getcwd()'), tmp_path)


def test_two_kernels_at_the_same_time(notebook_factory):
    with testbook(notebook_factory([])) as tb1, testbook(notebook_factory([])) as tb2:
        tb1.inject('x = 1')
        tb2.inject('x = 2')
        assert (tb1.value('x'), tb2.value('x')) == (1, 2)


def test_transport_can_be_overridden(notebook_factory):
    with testbook(notebook_factory([]), transport='tcp') as tb:
        assert tb.km.transport == 'tcp'
        assert tb.value('1 + 1') == 2


@ipc_only
def test_transport_falls_back_to_tcp_when_socket_path_is_too_long(
    notebook_factory, monkeypatch
):
    monkeypatch.setattr(tempfile, 'tempdir', '/tmp/' + 'x' * 100)

    assert TestbookNotebookClient(notebook_factory([])).transport == 'tcp'


def test_given_kernel_manager_is_not_changed(notebook_factory):
    km = AsyncKernelManager(kernel_name='python3')
    client = TestbookNotebookClient(notebook_factory([]), km=km)

    with client.setup_kernel(cleanup_kc=True):
        assert client.km is km
        assert km.transport == 'tcp'
