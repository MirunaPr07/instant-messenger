import { useEffect, useState } from "react";
import axios from "axios";
import "./App.css";

const API_BASE_URL = "http://127.0.0.1:8000/api";

function App() {
  const [token, setToken] = useState(localStorage.getItem("token") || "");
  const [activeTab, setActiveTab] = useState("dashboard");
  const [message, setMessage] = useState("");
  const [conversations, setConversations] = useState([]);
  const [selectedConversation, setSelectedConversation] = useState(null);
  const [messages, setMessages] = useState([]);
  const [newMessage, setNewMessage] = useState("");
  const [selectedFile, setSelectedFile] = useState(null);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [statusInfo, setStatusInfo] = useState(null);
  const [groups, setGroups] = useState([]);
  const [groupForm, setGroupForm] = useState({
    name: "",
    members: [],
  });
  const [csvFile, setCsvFile] = useState(null);
  const [csvImportResult, setCsvImportResult] = useState(null);

  const [profile, setProfile] = useState(null);
  const [profileForm, setProfileForm] = useState({
    username: "",
    full_name: "",
    study_year: "",
    profile_picture: "",
  });

  const [loginForm, setLoginForm] = useState({
    email: "student@unitest.ro",
    password: "parola123",
  });

  const [registerForm, setRegisterForm] = useState({
    email: "",
    password: "",
    username: "",
    full_name: "",
    study_year: "",
    role: "student",
  });

  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState([]);

  const [friendRequests, setFriendRequests] = useState([]);
  const [friends, setFriends] = useState([]);

  function getConversationTitle(conversation) {
    if (!conversation) {
      return "";
    }

    if (conversation.type === "group") {
      return conversation.name || "Grup fără nume";
    }

    const otherParticipant = conversation.participants?.find(
      (participant) => participant.email !== profile?.email
    );

    if (otherParticipant) {
      return otherParticipant.full_name || otherParticipant.username || otherParticipant.email;
    }

    return "Conversație directă";
  }

  function authHeaders() {
    return {
      Authorization: `Token ${token}`,
    };
  }

  async function handleLogin(event) {
    event.preventDefault();
    setMessage("");

    try {
      const response = await axios.post(`${API_BASE_URL}/auth/login/`, loginForm);
      localStorage.setItem("token", response.data.token);
      setToken(response.data.token);
      setMessage("Autentificare reușită.");
      setActiveTab("dashboard");
    } catch (error) {
      setMessage("Eroare la autentificare.");
      console.error(error.response?.data || error.message);
    }
  }

  async function handleRegister(event) {
    event.preventDefault();
    setMessage("");

    try {
      const response = await axios.post(`${API_BASE_URL}/auth/register/`, registerForm);
      localStorage.setItem("token", response.data.token);
      setToken(response.data.token);
      setMessage("Cont creat cu succes.");
      setActiveTab("dashboard");
    } catch (error) {
      setMessage("Eroare la creare cont.");
      console.error(error.response?.data || error.message);
    }
  }

  async function loadProfile() {
    try {
      const response = await axios.get(`${API_BASE_URL}/auth/profile/`, {
        headers: authHeaders(),
      });

      setProfile(response.data);
      setProfileForm({
        username: response.data.username || "",
        full_name: response.data.full_name || "",
        study_year: response.data.study_year || "",
        profile_picture: response.data.profile_picture || "",
      });
    } catch (error) {
      setMessage("Nu am putut încărca profilul.");
      console.error(error.response?.data || error.message);
    }
  }

  async function updateProfile(event) {
    event.preventDefault();
    setMessage("");

    try {
      const response = await axios.put(
        `${API_BASE_URL}/auth/profile/`,
        profileForm,
        {
          headers: authHeaders(),
        }
      );

      setProfile(response.data.profile);
      setMessage("Profil actualizat cu succes.");
    } catch (error) {
      setMessage("Eroare la actualizarea profilului.");
      console.error(error.response?.data || error.message);
    }
  }

  async function searchUsers(event) {
    event.preventDefault();
    setMessage("");

    try {
      const response = await axios.get(
        `${API_BASE_URL}/auth/users/search/?q=${encodeURIComponent(searchQuery)}`,
        {
          headers: authHeaders(),
        }
      );

      setSearchResults(response.data);
    } catch (error) {
      setMessage("Eroare la căutare.");
      console.error(error.response?.data || error.message);
    }
  }

  async function sendFriendRequest(username) {
    setMessage("");

    try {
      await axios.post(
        `${API_BASE_URL}/auth/friends/request/`,
        { username },
        {
          headers: authHeaders(),
        }
      );

      setMessage(`Cerere de prietenie trimisă către ${username}.`);
    } catch (error) {
      setMessage("Nu am putut trimite cererea de prietenie.");
      console.error(error.response?.data || error.message);
    }
  }

  async function loadFriendRequests() {
    try {
      const response = await axios.get(`${API_BASE_URL}/auth/friends/requests/`, {
        headers: authHeaders(),
      });

      setFriendRequests(response.data);
    } catch (error) {
      setMessage("Nu am putut încărca cererile de prietenie.");
      console.error(error.response?.data || error.message);
    }
  }

  async function acceptFriendRequest(requestId) {
    try {
      await axios.post(
        `${API_BASE_URL}/auth/friends/requests/${requestId}/accept/`,
        {},
        {
          headers: authHeaders(),
        }
      );

      setMessage("Cerere acceptată.");
      loadFriendRequests();
      loadFriends();
    } catch (error) {
      setMessage("Nu am putut accepta cererea.");
      console.error(error.response?.data || error.message);
    }
  }

  async function rejectFriendRequest(requestId) {
    try {
      await axios.post(
        `${API_BASE_URL}/auth/friends/requests/${requestId}/reject/`,
        {},
        {
          headers: authHeaders(),
        }
      );

      setMessage("Cerere refuzată.");
      loadFriendRequests();
    } catch (error) {
      setMessage("Nu am putut refuza cererea.");
      console.error(error.response?.data || error.message);
    }
  }

  async function loadFriends() {
    try {
      const response = await axios.get(`${API_BASE_URL}/auth/friends/`, {
        headers: authHeaders(),
      });

      setFriends(response.data);
    } catch (error) {
      setMessage("Nu am putut încărca lista de prieteni.");
      console.error(error.response?.data || error.message);
    }
  }

  async function loadConversations() {
    try {
      const response = await axios.get(`${API_BASE_URL}/chat/conversations/`, {
        headers: authHeaders(),
      });

      setConversations(response.data);
    } catch (error) {
      setMessage("Nu am putut încărca conversațiile.");
      console.error(error.response?.data || error.message);
    }
  }

  async function createDirectConversation(username) {
    setMessage("");

    try {
      const response = await axios.post(
        `${API_BASE_URL}/chat/conversations/direct/`,
        { username },
        {
          headers: authHeaders(),
        }
      );

      setMessage(response.data.message || "Conversație deschisă.");
      await loadConversations();

      if (response.data.conversation) {
        setSelectedConversation(response.data.conversation);
        await loadMessages(response.data.conversation.id);
        setActiveTab("chat");
      }
    } catch (error) {
      setMessage("Nu am putut crea conversația.");
      console.error(error.response?.data || error.message);
    }
  }

  async function loadMessages(conversationId) {
    try {
      const response = await axios.get(
        `${API_BASE_URL}/chat/conversations/${conversationId}/messages/`,
        {
          headers: authHeaders(),
        }
      );

      setMessages(response.data);
    } catch (error) {
      setMessage("Nu am putut încărca mesajele.");
      console.error(error.response?.data || error.message);
    }
  }

  async function openConversation(conversation) {
    setSelectedConversation(conversation);
    await loadMessages(conversation.id);
  }

  async function sendTextMessage(event) {
    event.preventDefault();

    if (!selectedConversation) {
      setMessage("Alege mai întâi o conversație.");
      return;
    }

    if (!newMessage.trim()) {
      setMessage("Mesajul nu poate fi gol.");
      return;
    }

    try {
      await axios.post(
        `${API_BASE_URL}/chat/conversations/${selectedConversation.id}/messages/send/`,
        { content: newMessage },
        {
          headers: authHeaders(),
        }
      );

      setNewMessage("");
      await loadMessages(selectedConversation.id);
      await loadConversations();
    } catch (error) {
      setMessage("Nu am putut trimite mesajul.");
      console.error(error.response?.data || error.message);
    }
  }

  async function sendFileMessage(event) {
    event.preventDefault();

    if (!selectedConversation) {
      setMessage("Alege mai întâi o conversație.");
      return;
    }

    if (!selectedFile) {
      setMessage("Alege un fișier.");
      return;
    }

    const formData = new FormData();
    formData.append("file", selectedFile);

    try {
      await axios.post(
        `${API_BASE_URL}/chat/conversations/${selectedConversation.id}/files/send/`,
        formData,
        {
          headers: {
            ...authHeaders(),
            "Content-Type": "multipart/form-data",
          },
        }
      );

      setSelectedFile(null);
      event.target.reset();

      await loadMessages(selectedConversation.id);
      await loadConversations();

      setMessage("Fișier trimis.");
    } catch (error) {
      setMessage("Nu am putut trimite fișierul.");
      console.error(error.response?.data || error.message);
    }
  }

  async function loadNotifications() {
    try {
      const response = await axios.get(`${API_BASE_URL}/notifications/`, {
        headers: authHeaders(),
      });

      setNotifications(response.data.notifications);
      setUnreadCount(response.data.unread_count);
    } catch (error) {
      setMessage("Nu am putut încărca notificările.");
      console.error(error.response?.data || error.message);
    }
  }

  async function markNotificationAsRead(notificationId) {
    try {
      await axios.post(
        `${API_BASE_URL}/notifications/${notificationId}/read/`,
        {},
        {
          headers: authHeaders(),
        }
      );

      await loadNotifications();
    } catch (error) {
      setMessage("Nu am putut marca notificarea ca citită.");
      console.error(error.response?.data || error.message);
    }
  }

  async function markAllNotificationsAsRead() {
    try {
      await axios.post(
        `${API_BASE_URL}/notifications/read-all/`,
        {},
        {
          headers: authHeaders(),
        }
      );

      await loadNotifications();
      setMessage("Toate notificările au fost marcate ca citite.");
    } catch (error) {
      setMessage("Nu am putut marca notificările ca citite.");
      console.error(error.response?.data || error.message);
    }
  }

  async function loadStatus() {
    try {
      const response = await axios.get(`${API_BASE_URL}/auth/status/`, {
        headers: authHeaders(),
      });

      setStatusInfo(response.data);
    } catch (error) {
      setMessage("Nu am putut încărca statusul.");
      console.error(error.response?.data || error.message);
    }
  }

  async function setAvailableStatus() {
    try {
      const response = await axios.post(
        `${API_BASE_URL}/auth/status/available/`,
        {},
        {
          headers: authHeaders(),
        }
      );

      setStatusInfo({
        status: response.data.status,
        last_seen: response.data.last_seen,
      });

      await loadProfile();
      setMessage("Status setat la available.");
    } catch (error) {
      setMessage("Nu am putut seta statusul.");
      console.error(error.response?.data || error.message);
    }
  }

  async function setAwayStatus() {
    try {
      const response = await axios.post(
        `${API_BASE_URL}/auth/status/away/`,
        {},
        {
          headers: authHeaders(),
        }
      );

      setStatusInfo({
        status: response.data.status,
        last_seen: response.data.last_seen,
      });

      await loadProfile();
      setMessage("Status setat la away.");
    } catch (error) {
      setMessage("Nu am putut seta statusul.");
      console.error(error.response?.data || error.message);
    }
  }

  async function loadGroups() {
    try {
      const response = await axios.get(`${API_BASE_URL}/chat/groups/list/`, {
        headers: authHeaders(),
      });

      setGroups(response.data);
    } catch (error) {
      setMessage("Nu am putut încărca grupurile.");
      console.error(error.response?.data || error.message);
    }
  }

  function toggleGroupMember(username) {
    const alreadySelected = groupForm.members.includes(username);

    if (alreadySelected) {
      setGroupForm({
        ...groupForm,
        members: groupForm.members.filter((member) => member !== username),
      });
    } else {
      setGroupForm({
        ...groupForm,
        members: [...groupForm.members, username],
      });
    }
  }

  async function createGroup(event) {
    event.preventDefault();
    setMessage("");

    try {
      const response = await axios.post(
        `${API_BASE_URL}/chat/groups/`,
        groupForm,
        {
          headers: authHeaders(),
        }
      );

      setMessage(response.data.message || "Grup creat cu succes.");
      setGroupForm({
        name: "",
        members: [],
      });

      await loadGroups();
      await loadConversations();
    } catch (error) {
      setMessage("Nu am putut crea grupul.");
      console.error(error.response?.data || error.message);
    }
  }

  async function openGroupChat(group) {
    setSelectedConversation(group);
    await loadMessages(group.id);
    setActiveTab("chat");
  }

  async function importCsvEmails(event) {
    event.preventDefault();
    setMessage("");
    setCsvImportResult(null);

    if (!csvFile) {
      setMessage("Alege un fișier CSV.");
      return;
    }

    const formData = new FormData();
    formData.append("file", csvFile);

    try {
      const response = await axios.post(
        `${API_BASE_URL}/auth/admin/import-emails/`,
        formData,
        {
          headers: {
            ...authHeaders(),
            "Content-Type": "multipart/form-data",
          },
        }
      );

      setCsvImportResult(response.data);
      setMessage("Import CSV finalizat.");
    } catch (error) {
      setMessage("Nu am putut importa CSV-ul.");
      console.error(error.response?.data || error.message);

      if (error.response?.data) {
        setCsvImportResult(error.response.data);
      }
    }
  }

  function handleLogout() {
    localStorage.removeItem("token");
    setToken("");
    setProfile(null);
    setMessage("Te-ai delogat.");
  }

  useEffect(() => {
    if (token) {
      loadProfile();
      loadFriendRequests();
      loadFriends();
      loadConversations();
      loadGroups();
      loadNotifications();
      loadStatus();
    }
  }, [token]);

  if (!token) {
    return (
      <div className="app">
        <h1>Instant Messenger</h1>
        <p className="subtitle">Frontend web React conectat la backend Django</p>

        {message && <div className="message">{message}</div>}

        <div className="grid">
          <section className="card">
            <h2>Autentificare</h2>

            <form onSubmit={handleLogin}>
              <label>Email</label>
              <input
                type="email"
                value={loginForm.email}
                onChange={(event) =>
                  setLoginForm({ ...loginForm, email: event.target.value })
                }
              />

              <label>Parolă</label>
              <input
                type="password"
                value={loginForm.password}
                onChange={(event) =>
                  setLoginForm({ ...loginForm, password: event.target.value })
                }
              />

              <button type="submit">Login</button>
            </form>
          </section>

          <section className="card">
            <h2>Creare cont</h2>

            <form onSubmit={handleRegister}>
              <label>Email instituțional</label>
              <input
                type="email"
                value={registerForm.email}
                onChange={(event) =>
                  setRegisterForm({ ...registerForm, email: event.target.value })
                }
              />

              <label>Parolă</label>
              <input
                type="password"
                value={registerForm.password}
                onChange={(event) =>
                  setRegisterForm({ ...registerForm, password: event.target.value })
                }
              />

              <label>Username</label>
              <input
                value={registerForm.username}
                onChange={(event) =>
                  setRegisterForm({ ...registerForm, username: event.target.value })
                }
              />

              <label>Nume complet</label>
              <input
                value={registerForm.full_name}
                onChange={(event) =>
                  setRegisterForm({ ...registerForm, full_name: event.target.value })
                }
              />

              <label>An de studiu</label>
              <input
                value={registerForm.study_year}
                onChange={(event) =>
                  setRegisterForm({ ...registerForm, study_year: event.target.value })
                }
              />

              <label>Rol</label>
              <select
                value={registerForm.role}
                onChange={(event) =>
                  setRegisterForm({ ...registerForm, role: event.target.value })
                }
              >
                <option value="student">Elev/Student</option>
                <option value="teacher">Profesor</option>
              </select>

              <button type="submit">Creează cont</button>
            </form>
          </section>
        </div>
      </div>
    );
  }

  return (
    <div className="app">
      <header className="topbar">
        <div>
          <h1>Instant Messenger</h1>
          <p className="subtitle">Aplicație academică de comunicare</p>
        </div>

        <button className="secondary" onClick={handleLogout}>
          Logout
        </button>
      </header>

      {message && <div className="message">{message}</div>}

      <nav className="tabs">
        {profile?.role === "admin" && (
          <button onClick={() => setActiveTab("admin")}>Admin</button>
        )}
        <button onClick={() => setActiveTab("dashboard")}>Dashboard</button>
        <button onClick={() => setActiveTab("profile")}>Profil</button>
        <button onClick={() => setActiveTab("search")}>Căutare utilizatori</button>
        <button onClick={() => setActiveTab("friends")}>Prieteni</button>
        <button onClick={() => setActiveTab("chat")}>Chat</button>
        <button onClick={() => setActiveTab("notifications")}>
          Notificări {unreadCount > 0 ? `(${unreadCount})` : ""}
        </button>

        <button onClick={() => setActiveTab("status")}>Status</button>
        <button onClick={() => setActiveTab("groups")}>Grupuri</button>
      </nav>

      {activeTab === "dashboard" && (
        <section className="card">
          <h2>Dashboard</h2>

          {profile && (
            <div className="profile">
              <h3>Profilul meu</h3>
              <p><strong>Email:</strong> {profile.email}</p>
              <p><strong>Username:</strong> {profile.username}</p>
              <p><strong>Nume:</strong> {profile.full_name}</p>
              <p><strong>Instituție:</strong> {profile.institution}</p>
              <p><strong>An:</strong> {profile.study_year || "-"}</p>
              <p><strong>Rol:</strong> {profile.role}</p>
              <p><strong>Status:</strong> {profile.status}</p>
            </div>
          )}
        </section>
      )}

      {activeTab === "profile" && (
        <section className="card">
          <h2>Editare profil</h2>

          <form onSubmit={updateProfile}>
            <label>Username</label>
            <input
              value={profileForm.username}
              onChange={(event) =>
                setProfileForm({ ...profileForm, username: event.target.value })
              }
            />

            <label>Nume complet</label>
            <input
              value={profileForm.full_name}
              onChange={(event) =>
                setProfileForm({ ...profileForm, full_name: event.target.value })
              }
            />

            <label>An de studiu</label>
            <input
              value={profileForm.study_year}
              onChange={(event) =>
                setProfileForm({ ...profileForm, study_year: event.target.value })
              }
            />

            <label>URL poză profil</label>
            <input
              value={profileForm.profile_picture}
              onChange={(event) =>
                setProfileForm({
                  ...profileForm,
                  profile_picture: event.target.value,
                })
              }
            />

            <button type="submit">Salvează profilul</button>
          </form>
        </section>
      )}

      {activeTab === "search" && (
        <section className="card">
          <h2>Căutare utilizatori</h2>

          <form onSubmit={searchUsers} className="search-form">
            <input
              placeholder="Caută după username, nume sau instituție"
              value={searchQuery}
              onChange={(event) => setSearchQuery(event.target.value)}
            />
            <button type="submit">Caută</button>
          </form>

          <div className="list">
            {searchResults.length === 0 && <p>Nu există rezultate afișate.</p>}

            {searchResults.map((user) => (
              <div className="list-item" key={user.email}>
                <div>
                  <strong>{user.full_name}</strong>
                  <p>@{user.username} • {user.institution}</p>
                  <p>{user.role} • status: {user.status}</p>
                </div>

                <button onClick={() => sendFriendRequest(user.username)}>
                  Adaugă prieten
                </button>
              </div>
            ))}
          </div>
        </section>
      )}

      {activeTab === "friends" && (
        <section className="grid">
          <div className="card">
            <h2>Cereri primite</h2>
            <button onClick={loadFriendRequests}>Reîncarcă cererile</button>

            <div className="list">
              {friendRequests.length === 0 && <p>Nu ai cereri primite.</p>}

              {friendRequests.map((request) => (
                <div className="list-item" key={request.id}>
                  <div>
                    <strong>{request.sender.full_name}</strong>
                    <p>@{request.sender.username}</p>
                  </div>

                  <div className="row-actions">
                    <button onClick={() => acceptFriendRequest(request.id)}>
                      Acceptă
                    </button>
                    <button
                      className="danger"
                      onClick={() => rejectFriendRequest(request.id)}
                    >
                      Refuză
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="card">
            <h2>Lista de prieteni</h2>
            <button onClick={loadFriends}>Reîncarcă prietenii</button>

            <div className="list">
              {friends.length === 0 && <p>Nu ai prieteni în listă.</p>}

              {friends.map((friend) => (
                <div className="list-item" key={friend.email}>
                  <div>
                    <strong>{friend.full_name}</strong>
                    <p>@{friend.username}</p>
                    <p>{friend.institution}</p>
                  </div>

                  <button onClick={() => createDirectConversation(friend.username)}>
                    Deschide chat
                  </button>
                </div>
              ))}
            </div>
          </div>
        </section>
      )}
      {activeTab === "chat" && (
        <section className="chat-layout">
          <div className="card chat-sidebar">
            <div className="section-header">
              <h2>Conversații</h2>
              <button onClick={loadConversations}>Reîncarcă</button>
            </div>

            <div className="list">
              {conversations.length === 0 && <p>Nu ai conversații încă.</p>}

              {conversations.map((conversation) => (
                <button
                  className={
                    selectedConversation?.id === conversation.id
                      ? "conversation-item active"
                      : "conversation-item"
                  }
                  key={conversation.id}
                  onClick={() => openConversation(conversation)}
                >
                  <strong>{getConversationTitle(conversation)}</strong>

                  <span>
                    {conversation.last_message
                      ? conversation.last_message.content
                      : "Fără mesaje încă"}
                  </span>
                </button>
              ))}
            </div>
          </div>

          <div className="card chat-main">
            {!selectedConversation ? (
              <p>Alege o conversație din stânga.</p>
            ) : (
              <>
                <h2>{getConversationTitle(selectedConversation)}</h2>
                <p className="conversation-subtitle">
                  {selectedConversation.participants
                    ?.map((participant) => participant.full_name || participant.username)
                    .join(", ")}
                </p>

                <div className="messages">
                  {messages.length === 0 && <p>Nu există mesaje încă.</p>}

                  {messages.map((msg) => (
                    <div
                      className={
                        msg.sender.email === profile?.email
                          ? "message-bubble mine"
                          : "message-bubble"
                      }
                      key={msg.id}
                    >
                      <strong>{msg.sender.full_name}</strong>

                      {msg.type === "text" && <p>{msg.content}</p>}

                      {msg.type === "file" && (
                        <p>
                          Fișier:{" "}
                          <a
                            href={
                              msg.file?.url?.startsWith("http")
                                ? msg.file.url
                                : `http://127.0.0.1:8000${msg.file?.url}`
                            }
                            target="_blank"
                            rel="noreferrer"
                          >
                            {msg.file?.original_name || msg.content}
                          </a>
                        </p>
                      )}

                      <small>{new Date(msg.created_at).toLocaleString()}</small>
                    </div>
                  ))}
                </div>

                <form className="message-form" onSubmit={sendTextMessage}>
                  <input
                    placeholder="Scrie un mesaj..."
                    value={newMessage}
                    onChange={(event) => setNewMessage(event.target.value)}
                  />
                  <button type="submit">Trimite</button>
                </form>

                <form className="file-form" onSubmit={sendFileMessage}>
                  <input
                    type="file"
                    onChange={(event) => setSelectedFile(event.target.files[0])}
                  />
                  <button type="submit">Trimite fișier</button>
                </form>
              </>
            )}
          </div>
        </section>
      )}

      {activeTab === "groups" && (
        <section className="grid">
          <div className="card">
            <h2>Creează grup</h2>

            <form onSubmit={createGroup}>
              <label>Nume grup</label>
              <input
                placeholder="Ex: Grupa IP"
                value={groupForm.name}
                onChange={(event) =>
                  setGroupForm({ ...groupForm, name: event.target.value })
                }
              />

              <label>Membri</label>

              <div className="checkbox-list">
                {friends.length === 0 && (
                  <p>Nu ai prieteni disponibili pentru creare grup.</p>
                )}

                {friends.map((friend) => (
                  <label className="checkbox-item" key={friend.email}>
                    <input
                      type="checkbox"
                      checked={groupForm.members.includes(friend.username)}
                      onChange={() => toggleGroupMember(friend.username)}
                    />
                    <span>
                      {friend.full_name} (@{friend.username})
                    </span>
                  </label>
                ))}
              </div>

              <button type="submit">Creează grup</button>
            </form>
          </div>

          <div className="card">
            <div className="section-header">
              <h2>Grupurile mele</h2>
              <button onClick={loadGroups}>Reîncarcă</button>
            </div>

            <div className="list">
              {groups.length === 0 && <p>Nu ai grupuri încă.</p>}

              {groups.map((group) => (
                <div className="list-item" key={group.id}>
                  <div>
                    <strong>{group.name}</strong>
                    <p>
                      Membri:{" "}
                      {group.participants
                        ?.map((participant) => participant.username)
                        .join(", ")}
                    </p>
                    <p>
                      Ultimul mesaj:{" "}
                      {group.last_message ? group.last_message.content : "—"}
                    </p>
                  </div>

                  <button onClick={() => openGroupChat(group)}>
                    Deschide chat
                  </button>
                </div>
              ))}
            </div>
          </div>
        </section>
      )}

      {activeTab === "notifications" && (
        <section className="card">
          <div className="section-header">
            <div>
              <h2>Notificări</h2>
              <p>Notificări necitite: {unreadCount}</p>
            </div>

            <div className="row-actions">
              <button onClick={loadNotifications}>Reîncarcă</button>
              <button onClick={markAllNotificationsAsRead}>
                Marchează toate ca citite
              </button>
            </div>
          </div>

          <div className="list">
            {notifications.length === 0 && <p>Nu ai notificări.</p>}

            {notifications.map((notification) => (
              <div
                className={
                  notification.is_read
                    ? "list-item notification read"
                    : "list-item notification unread"
                }
                key={notification.id}
              >
                <div>
                  <strong>{notification.title}</strong>
                  <p>{notification.body}</p>
                  <p>
                    Tip: {notification.type} •{" "}
                    {new Date(notification.created_at).toLocaleString()}
                  </p>
                </div>

                {!notification.is_read && (
                  <button onClick={() => markNotificationAsRead(notification.id)}>
                    Marchează citită
                  </button>
                )}
              </div>
            ))}
          </div>
        </section>
      )}
      {activeTab === "status" && (
        <section className="card">
          <h2>Status utilizator</h2>

          {statusInfo && (
            <div className="profile">
              <p>
                <strong>Status curent:</strong> {statusInfo.status}
              </p>
              <p>
                <strong>Last seen:</strong>{" "}
                {statusInfo.last_seen
                  ? new Date(statusInfo.last_seen).toLocaleString()
                  : "-"}
              </p>
            </div>
          )}

          <div className="row-actions status-actions">
            <button onClick={setAvailableStatus}>Setează available</button>
            <button className="secondary" onClick={setAwayStatus}>
              Setează away
            </button>
            <button onClick={loadStatus}>Reîncarcă status</button>
          </div>
        </section>
      )}

      {activeTab === "admin" && profile?.role === "admin" && (
        <section className="card">
          <h2>Admin - Import CSV</h2>

          <p>
            Încarcă un fișier CSV cu e-mailuri instituționale valide. Formatul
            obligatoriu este:
          </p>

          <pre className="code-block">
      {`email,institution_name,email_domain
      student3@unitest.ro,Universitatea Test,unitest.ro
      profesor3@unitest.ro,Universitatea Test,unitest.ro`}
          </pre>

          <form onSubmit={importCsvEmails} className="file-form">
            <input
              type="file"
              accept=".csv"
              onChange={(event) => setCsvFile(event.target.files[0])}
            />

            <button type="submit">Importă CSV</button>
          </form>

          {csvImportResult && (
            <div className="import-result">
              <h3>Rezultat import</h3>

              {csvImportResult.message && (
                <p>
                  <strong>Mesaj:</strong> {csvImportResult.message}
                </p>
              )}

              {csvImportResult.imported_count !== undefined && (
                <p>
                  <strong>Importate:</strong> {csvImportResult.imported_count}
                </p>
              )}

              {csvImportResult.skipped_count !== undefined && (
                <p>
                  <strong>Ignorate:</strong> {csvImportResult.skipped_count}
                </p>
              )}

              {csvImportResult.error && (
                <p className="error-text">
                  <strong>Eroare:</strong> {csvImportResult.error}
                </p>
              )}

              {csvImportResult.errors && csvImportResult.errors.length > 0 && (
                <div>
                  <strong>Erori pe rânduri:</strong>
                  <ul>
                    {csvImportResult.errors.map((error, index) => (
                      <li key={index}>{error}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </section>
      )}
    </div>
  );
}

export default App;