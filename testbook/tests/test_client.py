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


@pytest.fixture
def small_output_cache(notebook):
    """Fill up IPython's output cache after 11 results instead of 1000"""
    notebook.inject(
        """
        import warnings
        # Python shows a warning only once by default
        warnings.filterwarnings('always', message='Output cache limit')

        Out.clear()
        default_cache_size = get_ipython().displayhook.cache_size
        get_ipython().displayhook.cache_size = 11
        """,
        pop=True,
    )
    yield
    notebook.inject(
        'get_ipython().displayhook.cache_size = default_cache_size', pop=True
    )


@pytest.mark.usefixtures('small_output_cache')
@pytest.mark.parametrize(
    'code', ['sample_int * 2', 'doubled = sample_int * 2\ndoubled']
)
def test_value_after_output_cache_limit(code, notebook):
    assert [notebook.value(code) for _ in range(15)] == [84] * 15


@pytest.mark.usefixtures('small_output_cache')
def test_function_call_after_output_cache_limit(notebook):
    notebook.inject('def answer(): return 42', pop=True)
    answer = notebook.ref('answer')
    notebook.inject('Out.clear()', pop=True)
    assert [answer() for _ in range(15)] == [42] * 15


def test_value_leaves_no_trace_in_kernel(notebook):
    notebook.value('sample_int')
    notebook.inject('Out.clear()\nnames = {*globals(), "names"}', pop=True)

    assert notebook.value('sample_int') == 42

    assert notebook.value('len(Out)') == 0
    # IPython itself adds the inputs (_i1, _i2, ...)
    new_names = '[n for n in globals() if n not in names and not n.startswith("_i")]'
    assert notebook.value(new_names) == []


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
