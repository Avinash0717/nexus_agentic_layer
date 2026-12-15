from app.sessions import Sessions
def test_session_scoped_to_owner():
    s=Sessions(); cid=s.get(owner="token-a")
    assert s.get(cid,owner="token-a")==cid
    try: s.get(cid,owner="token-b")
    except PermissionError: pass
    else: raise AssertionError("Cross-user session access was allowed")
def test_session_message_history_is_bounded():
    s=Sessions();cid=s.get(owner="token-a")
    for i in range(30):s.add(cid,"user",str(i))
    assert len(s.data[cid]["messages"])==20
