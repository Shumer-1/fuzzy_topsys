(function () {
  const search = document.getElementById('professionSearch');
  const table = document.getElementById('professionTable');
  const empty = document.getElementById('emptySearch');

  if (search && table) {
    const rows = Array.from(table.querySelectorAll('tbody tr'));
    search.addEventListener('input', () => {
      const query = search.value.trim().toLocaleLowerCase('ru');
      let visible = 0;
      rows.forEach((row) => {
        const haystack = (row.dataset.search || row.textContent).toLocaleLowerCase('ru');
        const match = haystack.includes(query);
        row.hidden = !match;
        if (match) visible += 1;
      });
      if (empty) empty.hidden = visible !== 0;
    });
  }

  const reset = document.getElementById('resetWeights');
  const form = document.getElementById('preferenceForm');
  if (reset && form) {
    reset.addEventListener('click', () => {
      form.querySelectorAll('select.weight-select').forEach((select) => {
        select.value = 'M';
      });
    });
  }
})();
