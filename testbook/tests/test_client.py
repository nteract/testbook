from textwrap import dedent

import pytest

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


def test_preserves_kernel_error_timeout(notebook_factory):
    args = ['--Kernel.stop_on_error_timeout=5']
    client = TestbookNotebookClient(notebook_factory(), extra_arguments=args)

    assert client.extra_arguments == ['--Kernel.stop_on_error_timeout=5']


def test_adds_default_timeout_without_modifying_arguments(notebook_factory):
    args = ['--quiet']
    client = TestbookNotebookClient(notebook_factory(), extra_arguments=args)

    assert client.extra_arguments == ['--quiet', '--Kernel.stop_on_error_timeout=0']
    assert args == ['--quiet']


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
