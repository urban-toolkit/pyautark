/* global runtime, data */
const element = id => document.getElementById(id);
const pickup = element('pickup');
const destination = element('destination');
const controls = document.querySelector('fieldset');
const status = element('status');
const fail = error => { element('error').textContent = String(error); };
const options = rows => rows.map(([name, id]) => new Option(name, String(id)));
const slots = new Map();
let render;
let current;

// Dispose each previous widget before reusing its host. A newer brush can supersede
// queued work while DuckDB is still loading the previous distribution.
function draw(id, spec, height, traits, changed) {
    const slot = slots.get(id) ?? { pending: Promise.resolve(), revision: 0 };
    slots.set(id, slot);
    const revision = ++slot.revision;
    slot.pending = slot.pending.catch(fail).then(async () => {
        if (revision !== slot.revision) return;
        slot.dispose?.();
        // The runtime owns its children. Remove its old, fixed-height host as well.
        element(id).replaceChildren();
        const values = { spec: structuredClone(spec), height, selections: {}, ...traits };
        const listeners = new Map();
        let lastSelection = [];
        const model = {
            get: key => values[key],
            set(key, value) {
                if (key === 'selections') {
                    const plot = Object.keys(value).find(name => values.selections[name] !== value[name]);
                    lastSelection = value[plot] ?? [];
                }
                values[key] = value;
            },
            on: (event, handler) => listeners.set(event, handler),
            off: event => listeners.delete(event),
            save_changes() {
                if (revision === slot.revision) changed?.(values, listeners, lastSelection);
            },
        };
        slot.dispose = await render({ model, el: element(id) });
        const error = element(id).querySelector('pre');
        if (error) throw Error(error.textContent);
    });
    return slot.pending;
}

async function distribution(ids) {
    const points = ids.length ? ids.map(i => current.points[i]) : current.points;
    const rows = [];
    const summary = [];
    for (const airport of ['JFK', 'LaGuardia']) {
        const counts = data.bins.map(() => 0);
        for (const point of points) {
            if (point.airport === airport) point.counts.forEach((n, i) => { counts[i] += n; });
        }
        const total = counts.reduce((a, b) => a + b, 0);
        summary.push(total.toLocaleString('en-US') + ' ' + airport);
        if (total) data.bins.forEach((bin, i) => rows.push({ airport, bin, share: counts[i] / total }));
    }
    const hours = [...new Set(points.map(point => point.hour))].sort((a, b) => a - b);
    const label = ids.length ? hours.map(h => String(h).padStart(2, '0') + ':00').join(', ') : 'All pickup hours';
    status.textContent = [label, ...summary].join(' · ');
    const source = { type: 'json', outputTableName: 'distribution', jsonObject: rows };
    await draw('bars', { data: [source], plot: data.bars }, '340px', {});
}

function onPick(values, listeners) {
    const added = values.picked.choices.find(i => !current.picked.choices.includes(i));
    const control = element(element('role').value);
    const zone = String(data.zones[added]);
    if (!controls.disabled && zone !== destination.value && [...control.options].some(o => o.value === zone)) {
        control.value = zone;
        changeRoute().catch(fail);
    } else {
        values.picked = current.picked;
        listeners.get('change:picked')?.();
    }
}

async function changeRoute() {
    controls.disabled = true;
    element('error').textContent = '';
    const previous = destination.value;
    destination.replaceChildren(...options(data.destinations.filter(([, id]) => id !== Number(pickup.value))));
    if ([...destination.options].some(o => o.value === previous)) destination.value = previous;
    const key = pickup.value + '-' + destination.value;
    current = data.routes[key];
    document.body.dataset.route = '';
    try {
        const map = { ...current.map, data: [...data.base, ...current.map.data] };
        const tasks = [draw('map', map, '400px', {
            pick: ['choices'], picked: current.picked, feature_tooltip: { choices: { name: 'Zone' } },
        }, onPick)];
        if (data.airports) {
            tasks.push(draw('chart', current.chart, '340px', {}, values => {
                distribution(values.selections.hours).catch(fail);
            }), distribution([]));
        } else {
            const rows = current.chart.data[0].geojsonObject.features;
            const weekdays = rows.filter(row => row.properties.cohort === 'Weekday').length;
            const summary = weekdays + ' weekday and ' + (rows.length - weekdays) + ' weekend trips sampled';
            status.textContent = summary;
            tasks.push(draw('chart', current.chart, '880px', {}, (_values, _listeners, selected) => {
                status.textContent = summary + (selected?.length ? ' · ' + selected.length + ' selected' : '');
            }));
        }
        await Promise.all(tasks);
        document.body.dataset.route = key;
    } finally {
        controls.disabled = false;
    }
}

async function start() {
    const url = URL.createObjectURL(new Blob([runtime], { type: 'text/javascript' }));
    try {
        render = (await import(url)).default.render;
    } finally {
        URL.revokeObjectURL(url);
    }
    if (data.airports) {
        pickup.add(new Option('JFK and LaGuardia', '0'));
        element('pickupLabel').style.display = element('roleLabel').style.display = 'none';
        element('hint').textContent = 'Brush the timeline to compare trip durations for selected pickup hours. Clear the brush to restore all hours. The final bin includes trips of 120 minutes or more.';
    } else {
        pickup.replaceChildren(...options(data.origins));
        destination.add(new Option('Times Square', '230'));
        element('hint').textContent = 'Brush a scatterplot or click an hourly bar to highlight trips. Each group shows up to 400 trips in source order.';
    }
    for (const input of [pickup, destination]) input.onchange = () => changeRoute().catch(fail);
    await changeRoute();
}
start().catch(fail);
