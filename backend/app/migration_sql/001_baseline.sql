CREATE TABLE bookings (
	id INTEGER NOT NULL,
	user_id INTEGER NOT NULL,
	mentor_id INTEGER NOT NULL,
	session_date DATETIME NOT NULL,
	duration_minutes INTEGER NOT NULL,
	price INTEGER NOT NULL,
	status VARCHAR(20) NOT NULL,
	session_type VARCHAR(20) NOT NULL,
	notes TEXT,
	created_at DATETIME DEFAULT (CURRENT_TIMESTAMP) NOT NULL,
	updated_at DATETIME,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE,
	FOREIGN KEY(mentor_id) REFERENCES mentors (id) ON DELETE CASCADE
);

CREATE TABLE file_attachments (
	id INTEGER NOT NULL,
	original_filename VARCHAR(255) NOT NULL,
	stored_filename VARCHAR(255) NOT NULL,
	file_url VARCHAR(500) NOT NULL,
	mime_type VARCHAR(150),
	size_bytes INTEGER NOT NULL,
	category VARCHAR(50) NOT NULL,
	uploaded_by_user_id INTEGER NOT NULL,
	user_id INTEGER,
	mentor_id INTEGER,
	booking_id INTEGER,
	note_id INTEGER,
	created_at DATETIME DEFAULT (CURRENT_TIMESTAMP) NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(uploaded_by_user_id) REFERENCES users (id) ON DELETE CASCADE,
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE,
	FOREIGN KEY(mentor_id) REFERENCES mentors (id) ON DELETE CASCADE,
	FOREIGN KEY(booking_id) REFERENCES bookings (id) ON DELETE CASCADE,
	FOREIGN KEY(note_id) REFERENCES notes (id) ON DELETE CASCADE
);

CREATE TABLE mentors (
	id INTEGER NOT NULL,
	user_id INTEGER NOT NULL,
	name VARCHAR(150) NOT NULL,
	description TEXT NOT NULL,
	gender VARCHAR(20) NOT NULL,
	city VARCHAR(120) NOT NULL,
	price INTEGER NOT NULL,
	yoga_style VARCHAR(120) NOT NULL,
	rating FLOAT NOT NULL,
	experience_years INTEGER NOT NULL,
	photo_url VARCHAR(500),
	is_available BOOLEAN NOT NULL,
	created_at DATETIME DEFAULT (CURRENT_TIMESTAMP) NOT NULL,
	photo_file_id INTEGER,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE,
	FOREIGN KEY(photo_file_id) REFERENCES file_attachments (id) ON DELETE SET NULL
);

CREATE TABLE notes (
	id INTEGER NOT NULL,
	text TEXT NOT NULL,
	user_id INTEGER NOT NULL,
	created_at DATETIME DEFAULT (CURRENT_TIMESTAMP) NOT NULL,
	updated_at DATETIME,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE users (
	id INTEGER NOT NULL,
	username VARCHAR(100) NOT NULL,
	email VARCHAR(255) NOT NULL,
	hashed_password VARCHAR(255) NOT NULL,
	role VARCHAR(20) NOT NULL,
	city VARCHAR(120),
	yoga_style VARCHAR(120),
	experience TEXT,
	goals TEXT,
	created_at DATETIME DEFAULT (CURRENT_TIMESTAMP) NOT NULL,
	is_active BOOLEAN NOT NULL,
	avatar_file_id INTEGER,
	PRIMARY KEY (id),
	FOREIGN KEY(avatar_file_id) REFERENCES file_attachments (id) ON DELETE SET NULL
);

CREATE TABLE refresh_tokens (
	id INTEGER NOT NULL,
	token VARCHAR(1024) NOT NULL,
	user_id INTEGER NOT NULL,
	expires_at DATETIME NOT NULL,
	created_at DATETIME DEFAULT (CURRENT_TIMESTAMP) NOT NULL,
	is_active BOOLEAN NOT NULL,
	PRIMARY KEY (id),
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_bookings_created_at ON bookings (created_at);

CREATE INDEX ix_bookings_id ON bookings (id);

CREATE INDEX ix_bookings_mentor_id ON bookings (mentor_id);

CREATE INDEX ix_bookings_price ON bookings (price);

CREATE INDEX ix_bookings_session_date ON bookings (session_date);

CREATE INDEX ix_bookings_session_type ON bookings (session_type);

CREATE INDEX ix_bookings_status ON bookings (status);

CREATE INDEX ix_bookings_updated_at ON bookings (updated_at);

CREATE INDEX ix_bookings_user_id ON bookings (user_id);

CREATE INDEX ix_file_attachments_booking_id ON file_attachments (booking_id);

CREATE INDEX ix_file_attachments_category ON file_attachments (category);

CREATE INDEX ix_file_attachments_created_at ON file_attachments (created_at);

CREATE INDEX ix_file_attachments_id ON file_attachments (id);

CREATE INDEX ix_file_attachments_mentor_id ON file_attachments (mentor_id);

CREATE INDEX ix_file_attachments_mime_type ON file_attachments (mime_type);

CREATE INDEX ix_file_attachments_note_id ON file_attachments (note_id);

CREATE UNIQUE INDEX ix_file_attachments_stored_filename ON file_attachments (stored_filename);

CREATE INDEX ix_file_attachments_uploaded_by_user_id ON file_attachments (uploaded_by_user_id);

CREATE INDEX ix_file_attachments_user_id ON file_attachments (user_id);

CREATE INDEX ix_mentors_city ON mentors (city);

CREATE INDEX ix_mentors_created_at ON mentors (created_at);

CREATE INDEX ix_mentors_experience_years ON mentors (experience_years);

CREATE INDEX ix_mentors_gender ON mentors (gender);

CREATE INDEX ix_mentors_id ON mentors (id);

CREATE INDEX ix_mentors_is_available ON mentors (is_available);

CREATE INDEX ix_mentors_name ON mentors (name);

CREATE INDEX ix_mentors_price ON mentors (price);

CREATE INDEX ix_mentors_rating ON mentors (rating);

CREATE UNIQUE INDEX ix_mentors_user_id ON mentors (user_id);

CREATE INDEX ix_mentors_yoga_style ON mentors (yoga_style);

CREATE INDEX ix_notes_created_at ON notes (created_at);

CREATE INDEX ix_notes_id ON notes (id);

CREATE INDEX ix_notes_updated_at ON notes (updated_at);

CREATE INDEX ix_notes_user_id ON notes (user_id);

CREATE INDEX ix_users_city ON users (city);

CREATE INDEX ix_users_created_at ON users (created_at);

CREATE UNIQUE INDEX ix_users_email ON users (email);

CREATE INDEX ix_users_id ON users (id);

CREATE INDEX ix_users_is_active ON users (is_active);

CREATE INDEX ix_users_role ON users (role);

CREATE UNIQUE INDEX ix_users_username ON users (username);

CREATE INDEX ix_users_yoga_style ON users (yoga_style);

CREATE INDEX ix_refresh_tokens_created_at ON refresh_tokens (created_at);

CREATE INDEX ix_refresh_tokens_expires_at ON refresh_tokens (expires_at);

CREATE INDEX ix_refresh_tokens_id ON refresh_tokens (id);

CREATE INDEX ix_refresh_tokens_is_active ON refresh_tokens (is_active);

CREATE UNIQUE INDEX ix_refresh_tokens_token ON refresh_tokens (token);

CREATE INDEX ix_refresh_tokens_user_id ON refresh_tokens (user_id);
