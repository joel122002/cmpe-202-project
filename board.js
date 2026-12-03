const boardElement = document.querySelector('#board');
const results = document.querySelector('#results');
const search = document.querySelector('#search');
const sprint = document.querySelector('#sprint');
const dialog = document.querySelector('dialog');

function element(tag, value, className) {
  const node = document.createElement(tag);
  node.textContent = value;
  if (className) node.className = className;
  return node;
}

function buildCard(story) {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'card';
  const meta = element('span', '', 'card-meta');
  meta.append(
    element('span', story.assignedPerson),
    element('span', story.storyPoints + ' pt', 'card-points')
  );
  button.append(
    element('span', story.id, 'card-id'),
    element('strong', story.title),
    meta,
    element('span', story.status, 'card-meta card-status')
  );
  return { id: story.id, title: button.outerHTML };
}

function showStory(story) {
  dialog.querySelector('#story-id').textContent = story.id;
  dialog.querySelector('#story-title').textContent = story.title;
  dialog.querySelector('#description').textContent = story.description;

  const metadata = [
    ['Assignee', story.assignedPerson],
    ['Status', story.status],
    ['Sprint', story.sprintNumber],
    ['Story points', story.storyPoints],
    ['Started', story.startDatetime],
    ['Ended', story.endDatetime]
  ].map(([label, value]) => {
    const entry = document.createElement('div');
    entry.append(element('dt', label), element('dd', value));
    return entry;
  });
  dialog.querySelector('#metadata').replaceChildren(...metadata);
  dialog.querySelector('#criteria').replaceChildren(
    ...story.acceptanceCriteria.map(criterion => element('li', criterion))
  );
  dialog.querySelector('#commits').replaceChildren(...story.commits.map(commit => {
    const entry = document.createElement('li');
    entry.append(element('code', commit.hash), ' ' + commit.message);
    return entry;
  }));
  dialog.showModal();
}

async function loadBoard() {
  const response = await fetch('stories.json');
  if (!response.ok) throw new Error('Could not load stories');
  const { stories } = await response.json();
  const storyById = new Map(stories.map(story => [story.id, story]));
  const sprintNumbers = [...new Set(stories.map(story => story.sprintNumber))].sort((a, b) => a - b);

  document.querySelector('#summary').textContent =
    stories.length + ' stories across ' + sprintNumbers.length + ' sprints';

  const boards = sprintNumbers.map(number => {
    const title = 'Sprint ' + number;
    sprint.add(new Option(title, number));
    return {
      id: 'sprint-' + number,
      title,
      item: stories.filter(story => story.sprintNumber === number).map(buildCard)
    };
  });
  new jKanban({
    element: '#board',
    dragBoards: false,
    dragItems: false,
    boards,
    click(card) {
      showStory(storyById.get(card.dataset.eid));
    }
  });

  const columnElements = [...boardElement.querySelectorAll('.kanban-board')];
  const cards = [...boardElement.querySelectorAll('.kanban-item')].map(node => {
    const story = storyById.get(node.dataset.eid);
    return {
      node,
      story,
      searchText: [story.id, story.title, story.assignedPerson, story.description, story.status]
        .join(' ').toLowerCase()
    };
  });

  function filterStories() {
    const query = search.value.trim().toLowerCase();
    let visible = 0;
    for (const { node, story, searchText } of cards) {
      const matchesSprint = !sprint.value || story.sprintNumber === Number(sprint.value);
      node.hidden = !matchesSprint || !searchText.includes(query);
      if (!node.hidden) visible++;
    }
    for (const column of columnElements) {
      column.hidden = !column.querySelector('.kanban-item:not([hidden])');
    }
    results.textContent = visible
      ? 'Showing ' + visible + ' of ' + stories.length + ' stories'
      : 'No stories match your filters';
  }

  search.addEventListener('input', filterStories);
  sprint.addEventListener('change', filterStories);
  filterStories();
}

loadBoard().catch(error => {
  results.textContent = 'The stories could not be loaded. Try refreshing the page.';
  console.error(error);
});
