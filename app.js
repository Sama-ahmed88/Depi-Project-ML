(() => {
  const toast = (message) => {
    let el = document.querySelector('.sada-toast');
    if (!el) {
      el = document.createElement('div');
      el.className = 'sada-toast';
      el.setAttribute('role', 'status');
      Object.assign(el.style, {
        position: 'fixed', left: '50%', bottom: '28px', transform: 'translateX(-50%)',
        zIndex: '99999', padding: '12px 18px', borderRadius: '999px',
        background: '#f6efe4', color: '#14100a', font: '600 13px Inter Tight, sans-serif',
        boxShadow: '0 10px 40px rgba(0,0,0,.45)', maxWidth: 'min(90vw, 520px)',
        textAlign: 'center', opacity: '0', transition: 'opacity .18s ease'
      });
      document.body.appendChild(el);
    }
    el.textContent = message;
    el.style.opacity = '1';
    clearTimeout(el._hideTimer);
    el._hideTimer = setTimeout(() => { el.style.opacity = '0'; }, 2600);
  };

  const input = document.createElement('input');
  input.type = 'file';
  input.accept = '.wav,.mp3,.m4a,audio/wav,audio/mpeg,audio/mp4';
  input.hidden = true;
  input.setAttribute('aria-label', 'Choose an audio recording');
  document.addEventListener('DOMContentLoaded', () => document.body.appendChild(input));
  if (document.body) document.body.appendChild(input);

  document.addEventListener('click', (event) => {
    const drop = event.target.closest('#audio-drop, .drop');
    if (drop) {
      event.preventDefault();
      input.click();
      return;
    }

    const button = event.target.closest('button');
    if (!button) return;
    const label = (button.textContent || '').trim().replace(/\s+/g, ' ');

    if (label === 'Approve reply') {
      button.textContent = 'Reply approved ✓';
      button.disabled = true;
      button.style.opacity = '.78';
      toast('Suggested reply approved (demo).');
    } else if (label === 'Edit') {
      const reply = button.closest('.glass')?.querySelector('[dir="rtl"]');
      if (reply) {
        reply.setAttribute('contenteditable', 'true');
        reply.focus();
        reply.style.outline = '1px solid rgba(255,180,84,.55)';
        button.textContent = 'Save edit';
        toast('You can edit the suggested reply directly.');
      }
    } else if (label === 'Save edit') {
      const reply = button.closest('.glass')?.querySelector('[contenteditable="true"]');
      if (reply) {
        reply.removeAttribute('contenteditable');
        reply.style.outline = '';
      }
      button.textContent = 'Edit';
      toast('Reply changes saved in this demo session.');
    } else if (label === 'Reassign') {
      const department = window.prompt('Reassign this complaint to which team?', 'Technical Support');
      if (department && department.trim()) toast(`Complaint reassigned to ${department.trim()} (demo).`);
    } else if (label === 'Send to Technical Support') {
      button.textContent = 'Sent ✓';
      toast('Complaint marked as sent to Technical Support (demo).');
    }
  });

  input.addEventListener('change', () => {
    const file = input.files && input.files[0];
    if (!file) return;
    const drop = document.querySelector('#audio-drop, .drop');
    if (drop) {
      const title = drop.querySelector('span');
      if (title) title.textContent = file.name;
      const detail = drop.querySelectorAll('span')[1];
      if (detail) detail.textContent = `${(file.size / (1024 * 1024)).toFixed(2)} MB · selected locally`;
    }
    toast('Recording selected. Connect the transcription API to analyze its audio.');
  });
})();
