import React from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import NotesScreen from './NotesScreen';
import NotesService from '../../services/NotesService';

jest.mock('../../services/NotesService');
const service = NotesService as jest.Mocked<typeof NotesService>;
beforeEach(() => {
  jest.clearAllMocks();
  service.getNotes.mockResolvedValue({ success: true, data: [] });
});
it.each(['button', 'enter'])('rejects whitespace via %s without writing data', async (action) => {
  render(<NotesScreen />);
  const input = await screen.findByRole('textbox');
  fireEvent.change(input, { target: { value: '   ' } });
  if (action === 'button') fireEvent.click(screen.getByRole('button', { name: 'Добавить заметку' }));
  else fireEvent.keyDown(input, { key: 'Enter' });
  expect(await screen.findByRole('alert')).toHaveTextContent('Текст заметки не может быть пустым');
  expect(service.createNote).not.toHaveBeenCalled();
  expect(screen.getByText('У вас пока нет заметок')).toBeInTheDocument();
});
it('saves trimmed text and displays the saved note', async () => {
  service.createNote.mockResolvedValue({ success: true, data: {
    id: 1, text: 'Практика', createdAt: '2026-12-04T12:00:00Z', updatedAt: null,
  } });
  render(<NotesScreen />);
  fireEvent.change(await screen.findByRole('textbox'), { target: { value: '  Практика  ' } });
  fireEvent.click(screen.getByRole('button', { name: 'Добавить заметку' }));
  expect(await screen.findByText('Практика')).toBeInTheDocument();
  expect(service.createNote).toHaveBeenCalledWith('Практика');
});
