from nbformat import NotebookNode


class TestbookNode(NotebookNode):
    """
    Extends `NotebookNode` to perform assertions
    """

    def __init__(self, *args, **kw):
        super().__init__(*args, **kw)

    def _stream_text(self, name: str) -> str:
        return ''.join(
            output['text']
            for output in self['outputs']
            if output['output_type'] == 'stream' and output['name'] == name
        )

    @property
    def stdout(self) -> str:
        """Return stdout exactly as captured, or an empty string if absent."""
        return self._stream_text('stdout')

    @property
    def stderr(self) -> str:
        """Return stderr exactly as captured, or an empty string if absent."""
        return self._stream_text('stderr')

    @property
    def output_text(self) -> str:
        """Combine stdout and stderr and strip surrounding whitespace.

        Unlike cell_output_text(), this excludes text/plain results and displays.
        """
        text = ''
        for output in self['outputs']:
            if 'text' in output:
                text += output['text']

        return text.strip()

    @property
    def execute_result(self):
        """Return data from execute_result outputs"""
        return [
            output['data']
            for output in self['outputs']
            if output['output_type'] == 'execute_result'
        ]
