import pygame, sys, math, random, time
from enum import Enum
from typing import List, Optional, Dict, Tuple

pygame.init()
pygame.mixer.init(frequency=44100, size=-16, channels=1, buffer=256)

# ── Window ────────────────────────────────────────────────────────────────────
W, H, FPS = 1366, 768, 60

# ── Colours ───────────────────────────────────────────────────────────────────
C = {
    'bg':          (20,  18,  14),
    'bg2':         (30,  26,  20),
    'bg3':         (42,  36,  28),
    'border':      (60,  52,  38),
    'border_hi':   (110, 90,  55),
    'parchment':   (220, 200, 160),
    'parchment2':  (170, 150, 110),
    'parchment3':  (110,  96,  70),
    'gold':        (215, 165,  45),
    'gold_dark':   (160, 115,  20),
    'gold_light':  (255, 220, 100),
    'gold_bg':     (40,  34,  12),
    'green':       (85,  160,  80),
    'green_dark':  (55,  110,  50),
    'green_light': (140, 210, 130),
    'green_bg':    (18,  38,  15),
    'amber':       (200, 120,  30),
    'amber_dark':  (150,  85,  15),
    'amber_light': (240, 175,  80),
    'amber_bg':    (38,  26,  10),
    'violet':      (130,  90, 200),
    'violet_dark': (90,   55, 155),
    'violet_light':(175, 145, 235),
    'violet_bg':   (28,  18,  45),
    'red':         (190,  65,  55),
    'red_dark':    (140,  35,  25),
    'silver':      (180, 180, 190),
    'bronze':      (160, 100,  40),
    'black':       (0,    0,   0),
}

# ── Fonts ─────────────────────────────────────────────────────────────────────
F_TITLE = pygame.font.Font(None, 62)
F_HEAD  = pygame.font.Font(None, 46)
F_SUB   = pygame.font.Font(None, 34)
F_TEXT  = pygame.font.Font(None, 26)
F_SMALL = pygame.font.Font(None, 20)
F_TINY  = pygame.font.Font(None, 16)

# ── Procedural audio ──────────────────────────────────────────────────────────
def _sine_sound(freq, ms, vol=0.25, fade=True):
    try:
        import numpy as np
        rate = 44100; n = int(rate * ms / 1000)
        t   = np.linspace(0, ms/1000, n, False)
        env = np.sin(np.pi * np.arange(n)/n) if fade else np.ones(n)
        w   = (32767*vol*env*np.sin(2*np.pi*freq*t)).astype(np.int16)
        return pygame.sndarray.make_sound(np.column_stack([w,w]))
    except Exception:
        return None

SND_COIN   = _sine_sound(1047, 80,  0.18)
SND_FINISH = _sine_sound(659,  300, 0.22)
SND_BUMP   = _sine_sound(120,  60,  0.15, fade=False)

def play_snd(s):
    try:
        if s: s.play()
    except Exception: pass

# ── Enums ─────────────────────────────────────────────────────────────────────
class GameMode(Enum):
    MENU=1; PLAY=2; DP=3; GREEDY=4



# ── Data classes ──────────────────────────────────────────────────────────────
class ChallengeLevel:
    def __init__(self, name, rows, cols, coins, optimal):
        self.name=name; self.rows=rows; self.cols=cols
        self.coins=coins; self.optimal=optimal

class Particle:
    def __init__(self, x, y, color):
        a=random.uniform(0,2*math.pi); spd=random.uniform(50,160)
        self.x=float(x); self.y=float(y)
        self.vx=math.cos(a)*spd; self.vy=math.sin(a)*spd-70
        self.r=random.randint(2,5); self.life=1.0
        self.decay=random.uniform(1.8,3.5); self.color=color[:3]
    def update(self,dt):
        self.x+=self.vx*dt; self.y+=self.vy*dt
        self.vy+=220*dt; self.life-=self.decay*dt
        return self.life>0
    def draw(self,surf):
        a=max(0,min(255,int(self.life*255)))
        s=pygame.Surface((self.r*2,self.r*2),pygame.SRCALPHA)
        pygame.draw.circle(s,(*self.color,a),(self.r,self.r),self.r)
        surf.blit(s,(int(self.x)-self.r,int(self.y)-self.r))

# ── Helpers ───────────────────────────────────────────────────────────────────
def draw_badge(surf,text,x,y,bg,fg,font=None):
    font=font or F_TINY; ts=font.render(text,True,fg); pad=6
    r=pygame.Rect(x,y,ts.get_width()+pad*2,ts.get_height()+pad)
    pygame.draw.rect(surf,bg,r,border_radius=4); surf.blit(ts,(x+pad,y+pad//2)); return r

def lerp_color(a,b,t):
    return tuple(int(a[i]+(b[i]-a[i])*max(0,min(1,t))) for i in range(3))

def draw_bar(surf,x,y,w,h,ratio,bg,fill,bord,radius=6):
    pygame.draw.rect(surf,bg,(x,y,w,h),border_radius=radius)
    pygame.draw.rect(surf,bord,(x,y,w,h),2,border_radius=radius)
    if ratio>0:
        fw=max(h,int(w*min(1.0,ratio)))
        pygame.draw.rect(surf,fill,(x,y,fw,h),border_radius=radius)

# ══════════════════════════════════════════════════════════════════════════════
class Game:
    # ── Init ──────────────────────────────────────────────────────────────────
    def __init__(self):
        self.screen=pygame.display.set_mode((W,H))
        pygame.display.set_caption("The Robo Quest")
        self.clock=pygame.time.Clock(); self.dt=0.0

        self.mode=GameMode.MENU; self.running=True
        self.board_size={"rows":4,"cols":5}
        self.board=[]; self.robot_pos={"row":0,"col":0}
        self.coins_collected=0; self.path=[]
        self.game_over=False; self.dp_table=[]
        self.optimal_path=[]; self.greedy_path=[]
        self.show_dp_table=False; self.show_heatmap=False
        self.selected_level=None

        # Animation
        self.is_animating=False; self.anim_paused=False
        self.animation_step=0; self.last_anim_time=0
        self.animation_delay=550

        # DP table fill animation
        self.dp_fill_step=0; self.dp_fill_done=False
        self.dp_fill_time=0; self.dp_fill_delay=100

        # Step counter animation state
        self.step_anim_prev=0       # steps value last frame
        self.step_anim_flash=0.0    # 0→1 flash timer (seconds)
        self.step_digits_y: list=[0.0]*3  # per-digit scroll offset (odometer)

        # Bump flash
        self.bump_flash=0.0   # seconds remaining for red flash

        # Particles
        self.particles: List[Particle]=[]
        self._prev_coins=0

        # Overlays
        self.show_compare=False
        self.show_diverge=False

        # Personal bests  {level_name: coins}
        self.personal_bests: Dict[str,int]={}

        # Replay
        self.replay_path=[]
        self.replay_step=0
        self.is_replaying=False
        self.last_replay_time=0

        # Menu mini-preview animation
        self.preview_t=0.0   # time counter for menu card animations

        self._click_ids: set=set()

        self.challenge_levels=[
            ChallengeLevel("Easy Start",  3,3,[[0,1,0],[0,0,1],[1,0,1]],3),
            ChallengeLevel("Greedy Trap", 4,4,[[0,0,1,0],[1,0,0,0],[0,1,1,1],[0,0,0,1]],5),
            ChallengeLevel("Classic 4x5", 4,5,[[0,0,0,0,1],[0,1,0,1,0],[0,0,0,1,0],[0,0,1,0,1]],4),
            ChallengeLevel("Maze Master", 5,6,[[1,0,0,1,0,0],[0,1,0,0,1,0],[0,0,1,0,0,1],
                                               [1,0,0,1,0,0],[0,0,0,0,1,1]],6),
        ]

    # ── Board / algorithm ─────────────────────────────────────────────────────
    def init_board(self, level=None):
        if level:
            self.board_size={"rows":level.rows,"cols":level.cols}
            self.board=[r[:] for r in level.coins]
            self.selected_level=level
        else:
            rows=random.randint(3,6); cols=random.randint(3,7)
            self.board_size={"rows":rows,"cols":cols}
            self.board=[[1 if random.random()>0.55 else 0 for _ in range(cols)]for _ in range(rows)]
            self.selected_level=None

        self.robot_pos={"row":0,"col":0}
        self.coins_collected=self.board[0][0]
        self.path=[{"row":0,"col":0}]
        self.game_over=False
        self.is_animating=False; self.anim_paused=False
        self.animation_step=0
        self.show_compare=False; self.show_diverge=False
        self.particles=[]; self._prev_coins=self.board[0][0]
        self.bump_flash=0.0
        self.step_anim_prev=0; self.step_anim_flash=0.0
        self.dp_fill_step=0; self.dp_fill_done=False
        self.is_replaying=False; self.replay_step=0

        self.dp_table=self._calc_dp()
        self.optimal_path=self._traceback()
        self.greedy_path=self._calc_greedy()

    def _calc_dp(self):
        R,CC=len(self.board),len(self.board[0])
        dp=[[0]*(CC+1) for _ in range(R+1)]
        for i in range(1,R+1):
            for j in range(1,CC+1):
                dp[i][j]=max(dp[i-1][j],dp[i][j-1])+self.board[i-1][j-1]
        return dp

    def _traceback(self):
        R,CC=len(self.board),len(self.board[0])
        path=[]; i,j=R,CC
        while i>1 or j>1:
            path.insert(0,{"row":i-1,"col":j-1})
            if i==1: j-=1
            elif j==1: i-=1
            elif self.dp_table[i-1][j]>=self.dp_table[i][j-1]: i-=1
            else: j-=1
        path.insert(0,{"row":0,"col":0}); return path

    def _calc_greedy(self):
        R,CC=len(self.board),len(self.board[0])
        path=[{"row":0,"col":0}]; i,j=0,0
        while i<R-1 or j<CC-1:
            if i==R-1: j+=1
            elif j==CC-1: i+=1
            elif self.board[i+1][j]==1 and self.board[i][j+1]==0: i+=1
            elif self.board[i][j+1]==1 and self.board[i+1][j]==0: j+=1
            else: j+=1
            path.append({"row":i,"col":j})
        return path

    def _coins(self,path): return sum(self.board[p["row"]][p["col"]] for p in path)

    def _dp_opt(self):
        R=len(self.board); CC=len(self.board[0])
        return self.dp_table[R][CC] if self.dp_table else 0

    # ── Movement ──────────────────────────────────────────────────────────────
    def move_robot(self,direction):
        if self.game_over or self.is_animating or self.is_replaying: return
        r,c=self.robot_pos["row"],self.robot_pos["col"]
        nr,nc=r,c
        if direction=="down"  and r<self.board_size["rows"]-1: nr=r+1
        elif direction=="right" and c<self.board_size["cols"]-1: nc=c+1
        else:
            self.bump_flash=0.25
            play_snd(SND_BUMP); return

        self.robot_pos={"row":nr,"col":nc}
        self.path.append({"row":nr,"col":nc})
        if self.board[nr][nc]==1:
            self.coins_collected+=1
            self._spawn_particles(nr,nc,C['gold'])
            play_snd(SND_COIN)
        if nr==self.board_size["rows"]-1 and nc==self.board_size["cols"]-1:
            self._finish_play()

    def _finish_play(self):
        self.game_over=True
        play_snd(SND_FINISH)
        # Personal best
        key=self.selected_level.name if self.selected_level else "__random__"
        prev=self.personal_bests.get(key,0)
        if self.coins_collected>prev:
            self.personal_bests[key]=self.coins_collected

    # ── Particles ─────────────────────────────────────────────────────────────
    def _spawn_particles(self,row,col,color,n=20):
        bx,by,cell=self._board_coords()
        cx=bx+col*cell+cell//2; cy=by+row*cell+cell//2
        for _ in range(n): self.particles.append(Particle(cx,cy,color))

    def _board_coords(self):
        if not self.board: return 24,130,60
        R=len(self.board); CC=len(self.board[0])
        cell=min(72,(870-40)//CC,510//R)
        bw=cell*CC; bx=24+(870-bw)//2; by=84+46
        return bx,by,cell

    # ── Animation ─────────────────────────────────────────────────────────────
    def start_animation(self):
        self.robot_pos={"row":0,"col":0}; self.path=[]
        self.coins_collected=0; self.animation_step=0
        self.game_over=False; self.particles=[]; self._prev_coins=0
        self.is_animating=True; self.anim_paused=False
        self.last_anim_time=pygame.time.get_ticks()
        if self.mode==GameMode.DP:
            self.dp_fill_step=0; self.dp_fill_done=False
            self.dp_fill_time=pygame.time.get_ticks()

    def update_animation(self):
        if not self.is_animating or self.anim_paused: return
        now=pygame.time.get_ticks()
        if now-self.last_anim_time<self.animation_delay: return
        cur=self.optimal_path if self.mode==GameMode.DP else self.greedy_path
        if self.animation_step<len(cur):
            pos=cur[self.animation_step]
            self.robot_pos=pos
            self.path=cur[:self.animation_step+1]
            nc=self._coins(self.path)
            if nc>self._prev_coins:
                self._spawn_particles(pos["row"],pos["col"],C['gold'])
                play_snd(SND_COIN)
            self._prev_coins=nc; self.coins_collected=nc
            self.animation_step+=1; self.last_anim_time=now
        else:
            self.is_animating=False; self.game_over=True
            play_snd(SND_FINISH)

    def update_dp_fill(self):
        if self.dp_fill_done or not self.is_animating: return
        now=pygame.time.get_ticks()
        if now-self.dp_fill_time<self.dp_fill_delay: return
        R=len(self.board); CC=len(self.board[0])
        if self.dp_fill_step<R*CC:
            self.dp_fill_step+=1
        else:
            self.dp_fill_done=True
        self.dp_fill_time=now

    def start_replay(self):
        if len(self.path)<2: return
        self.replay_path=list(self.path)
        self.replay_step=0
        self.robot_pos=self.replay_path[0]
        self.is_replaying=True
        self.last_replay_time=pygame.time.get_ticks()

    def update_replay(self):
        if not self.is_replaying: return
        now=pygame.time.get_ticks()
        if now-self.last_replay_time<400: return
        if self.replay_step<len(self.replay_path):
            self.robot_pos=self.replay_path[self.replay_step]
            self.replay_step+=1; self.last_replay_time=now
        else:
            self.is_replaying=False

    # ── Divergence analysis ───────────────────────────────────────────────────
    def _divergence_analysis(self):
        """Return list of (step, pos, greedy_choice, dp_choice, greedy_coin, dp_coin, diverged)."""
        rows=[]
        g_path=self.greedy_path; o_path=self.optimal_path
        R=len(self.board); CC=len(self.board[0])
        # Walk common prefix and find where paths differ
        min_len=min(len(g_path),len(o_path))
        for k in range(min_len-1):
            gp=g_path[k]; gn=g_path[k+1]
            op=o_path[k]; on_=o_path[k+1]
            if gp!=op: break   # paths already diverged, can't compare further
            # What choices are available?
            r,c=gp["row"],gp["col"]
            can_d=r<R-1; can_r=c<CC-1
            if not (can_d and can_r): continue   # forced move, skip
            g_dir="DOWN" if gn["row"]>gp["row"] else "RIGHT"
            o_dir="DOWN" if on_["row"]>op["row"] else "RIGHT"
            diverged=(g_dir!=o_dir)
            g_coin=self.board[gn["row"]][gn["col"]]
            o_coin=self.board[on_["row"]][on_["col"]]
            rows.append({"step":k+1,"pos":f"({r},{c})","greedy":g_dir,
                          "optimal":o_dir,"g_coin":g_coin,"o_coin":o_coin,
                          "diverged":diverged})
        return rows

    # ── Rects ─────────────────────────────────────────────────────────────────
    def _game_rects(self):
        bx=24; bw=870; by0=84; bty=by0+4
        reset_r =pygame.Rect(bx+bw-148,bty,138,36)
        dptbl_r =pygame.Rect(bx+bw-302,bty,148,36)
        hmap_r  =pygame.Rect(bx+bw-464,bty,156,36)
        back_r  =pygame.Rect(W-200,14,178,44)
        ctrl_y  =by0+self._board_h()+16
        # Centre timer and move-limit under the grid (no arrow buttons)
        grid_cx =bx+bw//2
        timer_r =pygame.Rect(grid_cx-115,ctrl_y,110,34)
        mlim_r  =pygame.Rect(grid_cx+5,  ctrl_y,130,34)
        # algo controls
        anim_r  =pygame.Rect(24,ctrl_y,210,48)
        pause_r =pygame.Rect(242,ctrl_y,96,48)
        spd_r   =[pygame.Rect(24+350+i*90,ctrl_y,84,48) for i in range(3)]
        cmp_r   =pygame.Rect(24,ctrl_y,220,48)
        div_r   =pygame.Rect(252,ctrl_y,200,48)
        rep_r   =pygame.Rect(24,ctrl_y+58,180,38)
        # stub rects (unused but kept for event-handler compat)
        mv_d_r  =pygame.Rect(-999,-999,1,1)
        mv_r_r  =pygame.Rect(-999,-999,1,1)
        return {"back":back_r,"reset":reset_r,"dp_tbl":dptbl_r,"hmap":hmap_r,
                "mv_d":mv_d_r,"mv_r":mv_r_r,"timer":timer_r,"mlim":mlim_r,
                "anim":anim_r,"pause":pause_r,"spd":spd_r,
                "cmp":cmp_r,"div":div_r,"rep":rep_r}

    def _board_h(self):
        if not self.board: return 400
        R=len(self.board); CC=len(self.board[0])
        return min(72,820//CC,510//R)*R+60

    # ── Core draw helpers ─────────────────────────────────────────────────────
    def _t(self,txt,font,col): return font.render(txt,True,col)
    def _bc(self,surf,cx,cy):
        r=surf.get_rect(center=(cx,cy)); self.screen.blit(surf,r)

    def _panel(self,x,y,w,h,bg=None,bord=None,rad=10):
        bg=bg or C['bg2']; bord=bord or C['border']
        pygame.draw.rect(self.screen,bg,(x,y,w,h),border_radius=rad)
        pygame.draw.rect(self.screen,bord,(x,y,w,h),2,border_radius=rad)

    def _btn(self,bid,x,y,w,h,label,bg=None,fg=None,font=None,active=False):
        bg=bg or C['bg3']; fg=fg or C['parchment']; font=font or F_TEXT
        rect=pygame.Rect(x,y,w,h)
        mx,my=pygame.mouse.get_pos()
        hov=rect.collidepoint(mx,my); clk=bid in self._click_ids
        pygame.draw.rect(self.screen,C['black'],(x+3,y+3,w,h),border_radius=8)
        if clk:   dr=pygame.Rect(x+1,y+3,w,h); bc2=tuple(max(0,v-30) for v in bg)
        elif hov or active: dr=rect; bc2=tuple(min(255,v+25) for v in bg)
        else:     dr=rect; bc2=bg
        pygame.draw.rect(self.screen,bc2,dr,border_radius=8)
        bc=C['gold'] if active else (C['border_hi'] if (hov or clk) else C['border'])
        pygame.draw.rect(self.screen,bc,dr,2,border_radius=8)
        ts=font.render(label,True,fg); tr=ts.get_rect(center=dr.center)
        if clk: tr.y+=1
        self.screen.blit(ts,tr); return clk

    # ══════════════ MENU ══════════════════════════════════════════════════════
    def draw_menu(self):
        surf=self.screen; surf.fill(C['bg'])
        # Scanline bg
        for yy in range(0,H,2):
            t=yy/H
            r=int(C['bg'][0]+(C['bg3'][0]-C['bg'][0])*t)
            g=int(C['bg'][1]+(C['bg3'][1]-C['bg'][1])*t)
            b=int(C['bg'][2]+(C['bg3'][2]-C['bg'][2])*t)
            pygame.draw.line(surf,(r,g,b),(0,yy),(W,yy))
            if yy%4==0: pygame.draw.line(surf,(0,0,0),(0,yy+1),(W,yy+1))
        for xx in range(0,W,60): pygame.draw.line(surf,(30,27,20),(xx,0),(xx,H))
        for yy in range(0,H,60): pygame.draw.line(surf,(30,27,20),(0,yy),(W,yy))

        # Exit button
        er=pygame.Rect(W-130,14,110,40); mx0,my0=pygame.mouse.get_pos()
        eh=er.collidepoint(mx0,my0); ec="exit_btn" in self._click_ids
        pygame.draw.rect(surf,C['black'],(er.x+3,er.y+3,er.w,er.h),border_radius=8)
        eb=(er.x+1,er.y+3,er.w,er.h) if ec else (er.x,er.y,er.w,er.h)
        pygame.draw.rect(surf,(190,55,45) if eh else C['bg3'],eb,border_radius=8)
        pygame.draw.rect(surf,(220,80,60) if eh else C['red'],eb,2,border_radius=8)
        surf.blit(F_SMALL.render("EXIT GAME",True,C['parchment'] if eh else C['parchment2']),
                  F_SMALL.render("EXIT GAME",True,C['parchment']).get_rect(center=pygame.Rect(*eb).center))
        if ec: self.running=False

        # Title
        tx=W//2
        glow=pygame.Surface((720,120),pygame.SRCALPHA); glow.fill((215,165,45,22))
        surf.blit(glow,(tx-360,22))
        pygame.draw.line(surf,C['gold_dark'],(tx-360,22),(tx+360,22),1)
        pygame.draw.line(surf,C['gold_dark'],(tx-360,141),(tx+360,141),1)
        self._bc(self._t("THE ROBO QUEST",F_TITLE,C['gold']),tx,58)
        self._bc(self._t("COIN COLLECTOR",F_TITLE,C['parchment']),tx,102)
        self._bc(self._t("Navigate the grid and collect coins!",
                          F_TINY,C['parchment3']),tx,152)

        # Mode cards
        card_y=178; cw,ch=390,118; gap=28; total=3*cw+2*gap; cx0=(W-total)//2
        modes=[
            ("PLAY MODE",           "Control the robot yourself",  C['violet'],C['violet_bg'],GameMode.PLAY),
            ("DYNAMIC PROGRAMMING", "Guaranteed optimal path",     C['green'], C['green_bg'], GameMode.DP),
            ("GREEDY ALGORITHM",    "Fast heuristic approach",     C['amber'], C['amber_bg'], GameMode.GREEDY),
        ]
        mxp,myp=pygame.mouse.get_pos()
        for i,(title,desc,acc,bgc,gm) in enumerate(modes):
            cx2=cx0+i*(cw+gap)
            hov=pygame.Rect(cx2,card_y,cw,ch).collidepoint(mxp,myp)
            clk=f"mode_{i}" in self._click_ids
            pygame.draw.rect(surf,C['black'],(cx2+4,card_y+4,cw,ch),border_radius=12)
            pygame.draw.rect(surf,bgc,(cx2,card_y,cw,ch),border_radius=12)
            pygame.draw.rect(surf,acc if (hov or clk) else C['border'],
                             (cx2,card_y,cw,ch),2,border_radius=12)
            pygame.draw.rect(surf,acc,(cx2,card_y+16,4,ch-32),border_radius=2)
            self._menu_icon(surf,cx2+28,card_y+ch//2,acc,gm)
            tc=C['gold_light'] if hov else C['parchment']
            surf.blit(self._t(title,F_SUB,tc),(cx2+70,card_y+22))
            pygame.draw.line(surf,acc,(cx2+70,card_y+56),(cx2+cw-20,card_y+56),1)
            surf.blit(self._t(desc,F_TINY,C['parchment3'] if not hov else C['parchment2']),
                      (cx2+74,card_y+66))
            if self.board and self.selected_level:
                surf.blit(self._t(f"Loaded: {self.selected_level.name}",F_TINY,acc),(cx2+74,card_y+86))
            if clk:
                # Always (re-)initialise so we don't carry over a previous session
                if not self.board: self.init_board(self.challenge_levels[0])
                else: self.init_board(self.selected_level)  # re-init same level fresh
                self.mode=gm

        # Challenge levels
        sec_y=card_y+ch+24
        surf.blit(self._t("CHALLENGE LEVELS",F_SUB,C['gold']),(cx0,sec_y))
        lw=(total-gap)//2; lh=72
        for i,lv in enumerate(self.challenge_levels):
            rw=i//2; col=i%2
            lx=cx0+col*(lw+gap); ly=sec_y+40+rw*(lh+10)
            hov2=pygame.Rect(lx,ly,lw,lh).collidepoint(mxp,myp)
            sel=self.selected_level and self.selected_level.name==lv.name
            clk2=f"level_{i}" in self._click_ids
            pygame.draw.rect(surf,C['black'],(lx+3,ly+3,lw,lh),border_radius=10)
            pygame.draw.rect(surf,C['bg2'],(lx,ly,lw,lh),border_radius=10)
            bc=C['gold'] if sel else (C['border_hi'] if hov2 else C['border'])
            pygame.draw.rect(surf,bc,(lx,ly,lw,lh),2,border_radius=10)
            draw_badge(surf,f"#{i+1}",lx+12,ly+14,
                       C['gold'] if sel else C['bg3'],
                       C['black'] if sel else C['parchment2'],F_SMALL)
            surf.blit(self._t(lv.name,F_TEXT,C['parchment']),(lx+55,ly+14))
            surf.blit(self._t(f"{lv.rows}x{lv.cols} grid  |  {lv.optimal} coins optimal",
                               F_TINY,C['parchment3']),(lx+55,ly+44))
            # Personal best badge
            pb=self.personal_bests.get(lv.name)
            if pb is not None:
                rat=pb/lv.optimal if lv.optimal>0 else 0
                bcol=C['gold'] if rat>=1.0 else (C['silver'] if rat>=0.8 else C['bronze'])
                draw_badge(surf,f"Best: {pb}",lx+lw-90,ly+14,C['bg3'],bcol,F_TINY)
            if clk2: self.init_board(lv)

        # Custom board
        rand_y=sec_y+40+2*(lh+10)+18
        surf.blit(self._t("CUSTOM BOARD",F_SUB,C['gold']),(cx0,rand_y))
        if self._btn("rand_board",cx0,rand_y+38,320,48,"Generate Random Board",
                     bg=C['bg3'],fg=C['parchment'],font=F_TEXT):
            self.init_board()
        if self.board:
            lbl2=self.selected_level.name if self.selected_level \
                 else f"Random {self.board_size['rows']}x{self.board_size['cols']}"
            surf.blit(self._t(f"Loaded:  {lbl2}",F_SMALL,C['green_light']),(cx0+340,rand_y+52))

    def _menu_icon(self,surf,cx,cy,color,mode):
        s=18
        if mode==GameMode.PLAY:
            pygame.draw.polygon(surf,color,[(cx,cy-s),(cx+s//2,cy),(cx,cy-s//2)])
            pygame.draw.polygon(surf,color,[(cx,cy+s),(cx+s//2,cy),(cx,cy+s//2)])
            pygame.draw.rect(surf,color,(cx-s//4,cy-s//2,s//2,s))
        elif mode==GameMode.DP:
            for dr in range(-1,2):
                for dc in range(-1,2):
                    sh=color if (dr+dc)%2==0 else C['border_hi']
                    pygame.draw.circle(surf,sh,(cx+dc*10,cy+dr*10),4)
        else:
            pts=[(cx-4,cy-s),(cx+8,cy-2),(cx,cy-2),(cx+4,cy+s),(cx-8,cy+2),(cx,cy+2)]
            pygame.draw.polygon(surf,color,pts)

    def _draw_mini_preview(self,surf,cx,cy,mode,color):
        """3x3 miniature board with a tiny robot walking the sample path."""
        board=[[0,1,0],[0,0,1],[1,0,1]]
        cell=14; bw=3*cell; bh=3*cell
        ox=cx-bw//2; oy=cy-bh//2

        # Determine which step to show based on self.preview_t
        if mode==GameMode.DP:
            # traceback on sample
            path=[(0,0),(1,0),(2,0),(2,1),(2,2)]
        elif mode==GameMode.GREEDY:
            path=[(0,0),(0,1),(1,1),(1,2),(2,2)]
        else:
            path=[(0,0),(0,1),(0,2),(1,2),(2,2)]

        step=int(self.preview_t*1.5)%len(path)
        rx,ry=path[step]

        for r in range(3):
            for c in range(3):
                cr=pygame.Rect(ox+c*cell+1,oy+r*cell+1,cell-2,cell-2)
                in_p=(r,c) in path[:step+1]
                pygame.draw.rect(surf,C['amber_bg'] if in_p and mode==GameMode.GREEDY
                                      else (C['green_bg'] if in_p else C['bg3']),cr,border_radius=3)
                pygame.draw.rect(surf,color if in_p else C['border'],cr,1,border_radius=3)
                if board[r][c]==1 and not in_p:
                    pygame.draw.circle(surf,C['gold'],(ox+c*cell+cell//2,oy+r*cell+cell//2),3)
                if r==rx and c==ry:
                    rs=cell-4
                    rr2=pygame.Rect(ox+c*cell+2,oy+r*cell+2,rs,rs)
                    pygame.draw.rect(surf,color,rr2,border_radius=3)

    # ══════════════ GAME SCREEN ═══════════════════════════════════════════════
    def draw_game(self):
        if "back" in self._click_ids:
            # Full reset so next mode starts with a fresh board
            self.board=[]; self.selected_level=None
            self.game_over=False; self.is_animating=False
            self.path=[]; self.robot_pos={"row":0,"col":0}
            self.coins_collected=0; self.particles=[]
            self.show_compare=False; self.show_diverge=False
            self.mode=GameMode.MENU; return
        surf=self.screen; surf.fill(C['bg'])
        for xx in range(0,W,50): pygame.draw.line(surf,(28,24,18),(xx,0),(xx,H))
        for yy in range(0,H,50): pygame.draw.line(surf,(28,24,18),(0,yy),(W,yy))

        # Header
        pygame.draw.rect(surf,C['bg2'],(0,0,W,72))
        pygame.draw.line(surf,C['border_hi'],(0,72),(W,72),1)
        mi={GameMode.PLAY:("PLAY MODE",C['violet']),
            GameMode.DP:("DYNAMIC PROGRAMMING",C['green']),
            GameMode.GREEDY:("GREEDY ALGORITHM",C['amber'])}
        ttxt,tcol=mi[self.mode]
        pygame.draw.rect(surf,tcol,(0,0,6,72))
        surf.blit(self._t(ttxt,F_HEAD,tcol),(24,16))
        if self.selected_level:
            surf.blit(self._t(self.selected_level.name,F_TINY,C['parchment3']),(26,52))

        # Bump flash
        if self.bump_flash>0:
            fl=pygame.Surface((W,H),pygame.SRCALPHA)
            fl.fill((190,40,40,int(60*self.bump_flash/0.25)))
            surf.blit(fl,(0,0))

        gr=self._game_rects()
        self._btn("back",gr["back"].x,gr["back"].y,gr["back"].w,gr["back"].h,
                  "<  Back to Menu",bg=C['bg3'],fg=C['parchment2'],font=F_SMALL)

        self._draw_board(24,84,870)

        ctrl_y=84+self._board_h()+16
        if self.mode==GameMode.PLAY and not self.game_over:
            self._draw_play_ctrl(ctrl_y)
        elif self.mode==GameMode.PLAY and self.game_over:
            self._draw_post_play_ctrl(ctrl_y)
        elif self.mode in (GameMode.DP,GameMode.GREEDY):
            self._draw_algo_ctrl(ctrl_y)

        self._draw_stats(24+870+18,84,W-(24+870+18)-18)

        for p in self.particles: p.draw(surf)

        if self.show_compare:  self._overlay_compare()
        elif self.show_diverge: self._overlay_diverge()

    # ── Board ─────────────────────────────────────────────────────────────────
    def _draw_board(self,x,y,max_w):
        surf=self.screen
        if not self.board: return
        R=len(self.board); CC=len(self.board[0])
        cell=min(72,(max_w-40)//CC,510//R)
        bw=cell*CC; bh=cell*R
        bx=x+(max_w-bw)//2; by=y+46
        surf.blit(self._t("GAME BOARD",F_SUB,C['parchment2']),(x,y+8))
        gr=self._game_rects()
        if self._btn("reset",gr["reset"].x,gr["reset"].y,gr["reset"].w,gr["reset"].h,
                     "Reset Board",bg=C['bg3'],fg=C['parchment2'],font=F_SMALL):
            self.init_board(self.selected_level)
        if self.mode!=GameMode.PLAY:
            dr=gr["dp_tbl"]
            txt="Hide DP Table" if self.show_dp_table else "Show DP Table"
            if self._btn("dp_tbl",dr.x,dr.y,dr.w,dr.h,txt,
                         bg=C['green_bg'] if self.show_dp_table else C['bg3'],
                         fg=C['green_light'] if self.show_dp_table else C['parchment2'],
                         font=F_SMALL,active=self.show_dp_table):
                self.show_dp_table=not self.show_dp_table

        pygame.draw.rect(surf,C['border_hi'],(bx-8,by-8,bw+16,bh+16),border_radius=10)
        pygame.draw.rect(surf,C['bg'],(bx-6,by-6,bw+12,bh+12),border_radius=8)
        for r in range(R):
            for c in range(CC):
                self._draw_cell(bx+c*cell,by+r*cell,cell,r,c)
        self._draw_path_arrows(bx,by,cell)
        if self.mode==GameMode.DP and self.show_dp_table and self.is_animating:
            self._draw_dp_fill_overlay(bx,by,cell,R,CC)

    def _draw_cell(self,x,y,size,row,col):
        surf=self.screen
        has_coin=self.board[row][col]==1
        is_robot=self.robot_pos["row"]==row and self.robot_pos["col"]==col
        in_path=any(p["row"]==row and p["col"]==col for p in self.path)
        collected=in_path and has_coin

        pc={GameMode.PLAY:C['violet_bg'],GameMode.DP:C['green_bg'],GameMode.GREEDY:C['amber_bg']}
        bg_col=pc[self.mode] if in_path else C['bg2']

        r=pygame.Rect(x+2,y+2,size-4,size-4)
        pygame.draw.rect(surf,bg_col,r,border_radius=5)
        bc_map={GameMode.PLAY:C['violet'],GameMode.DP:C['green'],GameMode.GREEDY:C['amber']}
        bc=bc_map[self.mode] if in_path else C['border']
        pygame.draw.rect(surf,bc,r,1,border_radius=5)

        t=pygame.time.get_ticks()
        if has_coin and not collected:
            pulse=abs(math.sin(t/420))*0.14+0.86
            cr=int((size//2.6)*pulse); cc=(x+size//2,y+size//2)
            pygame.draw.circle(surf,C['gold_dark'],cc,cr+1)
            pygame.draw.circle(surf,C['gold'],cc,cr)
            pygame.draw.circle(surf,C['gold_light'],(cc[0]-cr//3,cc[1]-cr//3),cr//3)
            surf.blit(F_SMALL.render("$",True,C['black']),
                      F_SMALL.render("$",True,C['black']).get_rect(center=cc))
        if collected:
            cx2,cy2=x+size//2,y+size//2; d=size//5
            pygame.draw.polygon(surf,C['gold'],[(cx2,cy2-d),(cx2+d,cy2),(cx2,cy2+d),(cx2-d,cy2)])

        # Divergence highlight (greedy mode — show where it diverged from optimal)
        if self.mode==GameMode.GREEDY and self.game_over:
            g_set={(p["row"],p["col"]) for p in self.greedy_path}
            o_set={(p["row"],p["col"]) for p in self.optimal_path}
            if (row,col) in o_set and (row,col) not in g_set:
                # Optimal cell that greedy missed — green pulsing border
                pulse2=abs(math.sin(t/300))*0.5+0.5
                bc2=lerp_color(C['bg2'],C['green'],pulse2)
                pygame.draw.rect(surf,bc2,r,2,border_radius=5)

        if is_robot:
            bounce=abs(math.sin(t/260))*5
            rs=int(size*0.58); ry2=y+size//2-rs//2-int(bounce)
            rr=pygame.Rect(x+(size-rs)//2,ry2,rs,rs)
            pygame.draw.rect(surf,C['violet_dark'],(rr.x+2,rr.y+2,rr.w,rr.h),border_radius=7)
            pygame.draw.rect(surf,C['violet'],rr,border_radius=7)
            pygame.draw.rect(surf,C['violet_light'],rr,2,border_radius=7)
            ey=ry2+rs//3
            for ex in [rr.centerx-7,rr.centerx+7]:
                pygame.draw.circle(surf,C['parchment'],(ex,ey),4)
                pygame.draw.circle(surf,C['black'],(ex,ey),2)
            ax=rr.centerx
            pygame.draw.line(surf,C['violet_light'],(ax,ry2),(ax,ry2-9),2)
            pygame.draw.circle(surf,C['amber'],(ax,ry2-9),3)

        surf.blit(F_TINY.render(f"{row},{col}",True,C['parchment3']),(x+4,y+4))
        if self.show_dp_table and self.dp_table:
            v=str(self.dp_table[row+1][col+1])
            vb=pygame.Rect(x+size-22,y+size-18,18,14)
            pygame.draw.rect(surf,C['green_dark'],vb,border_radius=3)
            surf.blit(F_TINY.render(v,True,C['green_light']),
                      F_TINY.render(v,True,C['green_light']).get_rect(center=vb.center))

    def _draw_path_arrows(self,bx,by,cell):
        if len(self.path)<2: return
        pc={GameMode.PLAY:C['violet'],GameMode.DP:C['green'],GameMode.GREEDY:C['amber']}
        col=pc[self.mode]; s=cell//5
        for k in range(len(self.path)-1):
            a=self.path[k]; b=self.path[k+1]
            ax=bx+a["col"]*cell+cell//2; ay=by+a["row"]*cell+cell//2
            bx2=bx+b["col"]*cell+cell//2; by2=by+b["row"]*cell+cell//2
            pygame.draw.line(self.screen,col,(ax,ay),(bx2,by2),2)
            mx2=(ax+bx2)//2; my2=(ay+by2)//2
            if b["col"]>a["col"]: pts=[(mx2+s,my2),(mx2,my2-s//2),(mx2,my2+s//2)]
            else:                  pts=[(mx2,my2+s),(mx2-s//2,my2),(mx2+s//2,my2)]
            pygame.draw.polygon(self.screen,col,pts)

    def _draw_dp_fill_overlay(self,bx,by,cell,R,CC):
        surf=self.screen; filled=0
        formula_y=by+R*cell+8
        for i in range(1,R+1):
            for j in range(1,CC+1):
                filled+=1
                cx=bx+(j-1)*cell; cy=by+(i-1)*cell
                if filled<=self.dp_fill_step:
                    hl=pygame.Surface((cell-4,cell-4),pygame.SRCALPHA)
                    hl.fill((85,160,80,50)); surf.blit(hl,(cx+2,cy+2))
                elif filled==self.dp_fill_step+1:
                    pygame.draw.rect(surf,C['green_light'],(cx+2,cy+2,cell-4,cell-4),2,border_radius=5)
                    above=self.dp_table[i-1][j]; left=self.dp_table[i][j-1]
                    coin=self.board[i-1][j-1]
                    f=f"dp[{i}][{j}] = max({above},{left}) + {coin} = {self.dp_table[i][j]}"
                    fbg=pygame.Rect(bx-4,formula_y-2,len(f)*8+12,22)
                    pygame.draw.rect(surf,C['bg3'],fbg,border_radius=4)
                    pygame.draw.rect(surf,C['green'],fbg,1,border_radius=4)
                    surf.blit(F_SMALL.render(f,True,C['green_light']),(bx,formula_y))

    # ── Controls ──────────────────────────────────────────────────────────────
    def _draw_play_ctrl(self,ctrl_y):
        surf=self.screen

        # ── Animated step counter ─────────────────────────────────────────────
        steps=max(0,len(self.path)-1)
        if steps!=self.step_anim_prev:
            self.step_anim_flash=1.0
            self.step_anim_prev=steps
        if self.step_anim_flash>0:
            self.step_anim_flash=max(0.0,self.step_anim_flash-self.dt*3.5)
        flash=self.step_anim_flash

        # Widget dimensions — compact, centred on the grid strip (x=24, w=870)
        hw,hh=148,40; grid_cx=24+870//2; hx=grid_cx-hw//2; hy=ctrl_y-2

        # Soft glow halo (palette: parchment/gold tones)
        glow_alpha=int(25+flash*80)
        glow_col=lerp_color(C['border_hi'],C['gold'],flash)
        glow_surf=pygame.Surface((hw+20,hh+20),pygame.SRCALPHA)
        for gr_i in range(5,0,-1):
            a=max(0,glow_alpha-gr_i*12)
            pygame.draw.rect(glow_surf,(*glow_col,a),
                (gr_i,gr_i,hw+20-gr_i*2,hh+20-gr_i*2),border_radius=12)
        surf.blit(glow_surf,(hx-10,hy-10))

        # Panel background — dark parchment bg, border shifts gold on step
        bg_col=lerp_color(C['bg3'],C['gold_bg'],flash*0.6)
        pygame.draw.rect(surf,bg_col,(hx,hy,hw,hh),border_radius=8)
        bord_col=lerp_color(C['border'],C['gold'],flash)
        pygame.draw.rect(surf,bord_col,(hx,hy,hw,hh),2,border_radius=8)

        # "STEPS" label — left side, parchment tones
        lbl_col=lerp_color(C['parchment3'],C['parchment'],flash)
        lbl=F_TINY.render("STEPS",True,lbl_col)
        surf.blit(lbl,(hx+10,hy+hh//2-lbl.get_height()//2))

        # Thin vertical divider
        div_x=hx+44
        pygame.draw.line(surf,lerp_color(C['border'],C['border_hi'],flash),
                         (div_x,hy+7),(div_x,hy+hh-7),1)

        # Odometer digits (3 digits, compact)
        s_str=f"{steps:03d}"
        digit_w,digit_h=22,24
        digits_total=3*digit_w
        digit_x=hx+hw//2-digits_total//2+14   # nudge right of divider
        digit_y=hy+hh//2-digit_h//2

        for di,ch in enumerate(s_str):
            dx=digit_x+di*digit_w
            scroll_t=flash*max(0,(3-di))/3.0
            scroll_off=int(scroll_t*digit_h*1.3)

            # Digit slot bg — bg2 (the standard dark card colour)
            dg_bg=lerp_color(C['bg2'],C['gold_bg'],scroll_t*0.5)
            pygame.draw.rect(surf,dg_bg,(dx,digit_y,digit_w-2,digit_h),border_radius=4)

            clip=pygame.Rect(dx,digit_y,digit_w-2,digit_h)
            old_clip=surf.get_clip(); surf.set_clip(clip)

            # Outgoing digit scrolls up
            if scroll_off>0:
                prev_d=str((int(ch)-1)%10)
                pd_col=lerp_color(C['parchment3'],C['parchment2'],scroll_t)
                pd_surf=F_TEXT.render(prev_d,True,pd_col)
                surf.blit(pd_surf,(dx+3,digit_y-digit_h+scroll_off))

            # Current digit — parchment idle, gold on flash
            d_col=lerp_color(C['parchment2'],C['gold'],flash)
            d_surf=F_TEXT.render(ch,True,d_col)
            surf.blit(d_surf,(dx+3,digit_y+scroll_off))
            surf.set_clip(old_clip)

            # Slot top/bottom lines
            pygame.draw.line(surf,bord_col,(dx,digit_y),(dx+digit_w-2,digit_y),1)
            pygame.draw.line(surf,bord_col,(dx,digit_y+digit_h),(dx+digit_w-2,digit_y+digit_h),1)

        # Tiny footprint dots trailing to the right (palette: gold/parchment)
        fp_base_x=hx+hw-10
        for fp_i in range(min(steps,3)):
            fpa=int(255*(0.20+0.22*fp_i))
            fp_col=lerp_color(C['parchment3'],C['gold_dark'],fp_i/2.0)
            fp_s=pygame.Surface((5,7),pygame.SRCALPHA)
            pygame.draw.ellipse(fp_s,(*fp_col,fpa),(0,0,5,7))
            surf.blit(fp_s,(fp_base_x-(fp_i*7),hy+hh//2-3))

        # Hint text just below the widget
        hint=self._t("Arrow keys / WASD  ·  move RIGHT or DOWN",F_TINY,C['parchment3'])
        surf.blit(hint,hint.get_rect(centerx=grid_cx,top=hy+hh+6))

    def _draw_post_play_ctrl(self,ctrl_y):
        gr=self._game_rects()
        cr=gr["cmp"]; dr=gr["div"]; rr2=gr["rep"]
        if self._btn("cmp",cr.x,cr.y,cr.w,cr.h,"Compare vs Optimal",
                     bg=C['green_dark'],fg=C['parchment'],font=F_TEXT):
            self.show_compare=not self.show_compare; self.show_diverge=False
        if self._btn("div",dr.x,dr.y,dr.w,dr.h,"Divergence Analysis",
                     bg=C['amber_dark'],fg=C['parchment'],font=F_TEXT):
            self.show_diverge=not self.show_diverge; self.show_compare=False
        if self._btn("rep",rr2.x,rr2.y,rr2.w,rr2.h,
                     "Replay Run" if not self.is_replaying else "Replaying...",
                     bg=C['violet_dark'],fg=C['parchment'],font=F_SMALL):
            if not self.is_replaying: self.start_replay()

    def _draw_algo_ctrl(self,ctrl_y):
        gr=self._game_rects(); ar=gr["anim"]; pr=gr["pause"]
        if self.is_animating:
            self._btn("anim",ar.x,ar.y,ar.w,ar.h,"Running...",
                      bg=C['bg3'],fg=C['parchment3'],font=F_TEXT)
            pl="Resume" if self.anim_paused else "Pause"
            if self._btn("pause",pr.x,pr.y,pr.w,pr.h,pl,
                         bg=C['amber_dark'] if self.anim_paused else C['bg3'],
                         fg=C['parchment'],font=F_SMALL,active=self.anim_paused):
                self.anim_paused=not self.anim_paused
        else:
            if self._btn("anim",ar.x,ar.y,ar.w,ar.h,"Start Animation",
                         bg=C['green_dark'],fg=C['parchment'],font=F_TEXT):
                self.start_animation()
        # Divergence overlay toggle (greedy only)
        if self.mode==GameMode.GREEDY and self.game_over:
            divr=gr["div"]
            if self._btn("div",divr.x,divr.y,divr.w,divr.h,"Divergence Analysis",
                         bg=C['amber_dark'],fg=C['parchment'],font=F_TEXT):
                self.show_diverge=not self.show_diverge; self.show_compare=False
        # Speed is always Normal (550ms) — no buttons needed
        self.animation_delay=550

    # ── Stats panel ───────────────────────────────────────────────────────────
    def _draw_stats(self,x,y,w):
        surf=self.screen
        self._panel(x,y,w,H-y-18,C['bg2'],C['border'])
        R=len(self.board) if self.board else 0
        CC=len(self.board[0]) if self.board else 0
        dp_opt=self._dp_opt()
        yy=y+16
        surf.blit(self._t("STATISTICS",F_SUB,C['parchment2']),(x+14,yy)); yy+=42

        items=[("Coins Collected",str(self.coins_collected),C['gold'],C['gold_bg']),
               ("Steps Taken",str(max(0,len(self.path)-1)),C['violet_light'],C['violet_bg']),
               ("Optimal (DP)",str(dp_opt),C['green_light'],C['green_bg'])]
        for stitle,sval,scol,sbg in items:
            self._panel(x+10,yy,w-20,58,sbg,scol,8)
            surf.blit(F_TINY.render(stitle,True,C['parchment3']),(x+22,yy+10))
            surf.blit(F_SUB.render(sval,True,scol),(x+22,yy+28))
            yy+=68

        # Efficiency progress bar
        yy+=4
        surf.blit(self._t("Efficiency",F_TINY,C['parchment3']),(x+14,yy)); yy+=16
        ratio=self.coins_collected/dp_opt if dp_opt>0 else 0
        fill=lerp_color(C['red'],C['gold'],ratio)
        if ratio>=1.0: fill=C['gold']
        draw_bar(surf,x+10,yy,w-20,14,ratio,C['bg3'],fill,C['border'])
        pct=self._t(f"{int(ratio*100)}%",F_TINY,fill)
        surf.blit(pct,pct.get_rect(centerx=x+w//2,top=yy)); yy+=28

        # Personal best
        key=self.selected_level.name if self.selected_level else None
        if key and key in self.personal_bests:
            pb=self.personal_bests[key]
            rat=pb/dp_opt if dp_opt>0 else 0
            mc=C['gold'] if rat>=1.0 else (C['silver'] if rat>=0.8 else C['bronze'])
            lbl="GOLD" if rat>=1.0 else ("SILVER" if rat>=0.8 else "BRONZE")
            self._panel(x+10,yy,w-20,36,C['bg3'],mc,6)
            surf.blit(self._t(f"Best: {pb} coins  [{lbl}]",F_SMALL,mc),(x+20,yy+10))
            yy+=46

        # Algo info
        yy+=8
        surf.blit(self._t("ALGORITHM INFO",F_SUB,C['parchment2']),(x+14,yy)); yy+=36
        if self.mode==GameMode.PLAY:
            lines=[("Goal: reach bottom-right",C['parchment2']),
                   ("Moves: RIGHT or DOWN only",C['parchment2']),
                   (f"Optimal: {dp_opt} coins",C['green_light'])]
        elif self.mode==GameMode.DP:
            lines=[("Dynamic Programming",C['green_light']),
                   ("dp[i][j]=max(dp[i-1][j],",C['parchment2']),
                   ("  dp[i][j-1])+board[i][j]",C['parchment2']),
                   ("Time:  O(n x m)",C['parchment2']),
                   ("Space: O(n x m)",C['parchment2']),
                   ("Result: ALWAYS optimal",C['green'])]
        else:
            lines=[("Greedy Heuristic",C['amber_light']),
                   ("Pick best immediate move",C['parchment2']),
                   ("No look-ahead",C['parchment2']),
                   ("Time:  O(n + m)",C['parchment2']),
                   ("Space: O(n + m)",C['parchment2']),
                   ("May miss optimal",C['amber'])]
        for ltxt,lcol in lines:
            surf.blit(F_SMALL.render(ltxt,True,lcol),(x+18,yy)); yy+=22

        # Quest complete — clipped inside stats panel
        if self.game_over:
            yy+=10
            pw=w-20; px2=x+10; pcx=px2+pw//2
            panel_bottom=y+(H-y-18)-10   # bottom of stats panel
            if self.mode==GameMode.PLAY:
                if self.coins_collected==dp_opt:
                    bt,bc=("Perfect — optimal!",C['green'])
                else:
                    bt,bc=(f"Missed {dp_opt-self.coins_collected} coin(s)",C['amber'])
                blines=[(f"Your score: {self.coins_collected}",C['parchment']),(bt,bc)]
            elif self.mode==GameMode.DP:
                blines=[(f"Collected: {self._coins(self.optimal_path)} coins",C['parchment']),
                        ("DP guarantees optimal!",C['green'])]
            else:
                gc=self._coins(self.greedy_path)
                bt,bc=("Greedy found optimal!",C['green']) if gc==dp_opt \
                      else (f"Missed {dp_opt-gc} coin(s)",C['amber'])
                blines=[(f"Collected: {gc} coins",C['parchment']),(bt,bc)]
            ph=32+30+len(blines)*28+14
            # Make sure the card fits; shrink if needed
            if yy+ph>panel_bottom: ph=panel_bottom-yy
            if ph<40: return   # not enough room — skip
            self._panel(px2,yy,pw,ph,C['bg3'],C['gold'],10)
            go=self._t("QUEST COMPLETE",F_TEXT,C['gold'])
            surf.blit(go,go.get_rect(centerx=pcx,top=yy+8))
            pygame.draw.line(surf,C['gold_dark'],(px2+16,yy+32),(px2+pw-16,yy+32),1)
            for i,(lt,lc) in enumerate(blines):
                ty=yy+40+i*26
                if ty+20>yy+ph: break
                s2=F_SMALL.render(lt,True,lc)
                surf.blit(s2,s2.get_rect(centerx=pcx,top=ty))

    # ── Comparison overlay ────────────────────────────────────────────────────
    def _overlay_compare(self):
        surf=self.screen
        ow,oh=W-80,H-80; ox,oy=40,40
        bg=pygame.Surface((W,H),pygame.SRCALPHA); bg.fill((0,0,0,185)); surf.blit(bg,(0,0))
        pygame.draw.rect(surf,C['bg2'],(ox,oy,ow,oh),border_radius=16)
        pygame.draw.rect(surf,C['gold'],(ox,oy,ow,oh),2,border_radius=16)
        title=self._t("PATH COMPARISON",F_HEAD,C['gold'])
        surf.blit(title,title.get_rect(centerx=ox+ow//2,top=oy+14))
        pygame.draw.line(surf,C['gold_dark'],(ox+30,oy+58),(ox+ow-30,oy+58),1)
        R=len(self.board); CC=len(self.board[0])
        half=(ow-60)//2
        cell=min(52,(half-40)//CC,(oh-130)//R)
        dp_opt=self._dp_opt()
        paths=[("YOUR PATH",self.path,C['violet'],C['violet_bg']),
               ("OPTIMAL",self.optimal_path,C['green'],C['green_bg'])]
        for pi,(label,path,acc,pbg) in enumerate(paths):
            px=ox+30+pi*(half+20)
            pygame.draw.rect(surf,C['bg3'],(px,oy+68,half,oh-88),border_radius=10)
            pygame.draw.rect(surf,acc,(px,oy+68,half,oh-88),2,border_radius=10)
            coins_h=self._coins(path)
            sc=C['green_light'] if coins_h==dp_opt else C['amber_light']
            sub=self._t(f"{label}  —  {coins_h} coins",F_SUB,sc)
            surf.blit(sub,sub.get_rect(centerx=px+half//2,top=oy+78))
            bx2=px+(half-cell*CC)//2; by2=oy+114
            path_set={(p["row"],p["col"]) for p in path}
            for row in range(R):
                for col in range(CC):
                    cx2=bx2+col*cell; cy2=by2+row*cell
                    in_p=(row,col) in path_set
                    cr=pygame.Rect(cx2+1,cy2+1,cell-2,cell-2)
                    pygame.draw.rect(surf,pbg if in_p else C['bg2'],cr,border_radius=4)
                    pygame.draw.rect(surf,acc if in_p else C['border'],cr,1,border_radius=4)
                    if self.board[row][col]==1:
                        cc2=(cx2+cell//2,cy2+cell//2)
                        pygame.draw.circle(surf,C['gold'] if in_p else C['gold_dark'],cc2,cell//3)
                    if (row,col)==(R-1,CC-1):
                        lbl2=F_TINY.render("END",True,acc)
                        surf.blit(lbl2,lbl2.get_rect(center=(cx2+cell//2,cy2+cell//2)))
            for k in range(len(path)-1):
                a=path[k]; b=path[k+1]
                pygame.draw.line(surf,acc,
                    (bx2+a["col"]*cell+cell//2,by2+a["row"]*cell+cell//2),
                    (bx2+b["col"]*cell+cell//2,by2+b["row"]*cell+cell//2),2)
        close_r=pygame.Rect(ox+ow//2-60,oy+oh-48,120,36)
        if self._btn("close_cmp",close_r.x,close_r.y,close_r.w,close_r.h,
                     "Close",bg=C['bg3'],fg=C['parchment2'],font=F_SMALL):
            self.show_compare=False

    # ── Divergence overlay ────────────────────────────────────────────────────
    def _overlay_diverge(self):
        surf=self.screen
        ow,oh=W-100,H-80; ox,oy=50,40
        bg=pygame.Surface((W,H),pygame.SRCALPHA); bg.fill((0,0,0,185)); surf.blit(bg,(0,0))
        pygame.draw.rect(surf,C['bg2'],(ox,oy,ow,oh),border_radius=16)
        pygame.draw.rect(surf,C['amber'],(ox,oy,ow,oh),2,border_radius=16)
        title=self._t("DIVERGENCE ANALYSIS  —  Where Greedy Diverges from Optimal",F_SUB,C['amber_light'])
        surf.blit(title,title.get_rect(centerx=ox+ow//2,top=oy+14))
        pygame.draw.line(surf,C['amber_dark'],(ox+30,oy+48),(ox+ow-30,oy+48),1)

        rows=self._divergence_analysis()
        headers=["Step","Position","Greedy chose","DP chose","G coin","O coin","Diverged?"]
        col_w=[55,90,120,120,70,70,100]
        hx=ox+20; hy=oy+58
        for i,(h,cw) in enumerate(zip(headers,col_w)):
            surf.blit(F_SMALL.render(h,True,C['parchment2']),(hx,hy)); hx+=cw
        pygame.draw.line(surf,C['border_hi'],(ox+20,hy+18),(ox+ow-20,hy+18),1)

        if not rows:
            msg=self._t("No free-choice decision points found (all moves were forced).",
                        F_TEXT,C['parchment3'])
            surf.blit(msg,msg.get_rect(centerx=ox+ow//2,top=hy+40))
        else:
            for ri,row in enumerate(rows):
                ry2=hy+28+ri*26
                if ry2>oy+oh-60: break
                vals=[str(row["step"]),row["pos"],row["greedy"],row["optimal"],
                      str(row["g_coin"]),str(row["o_coin"]),
                      "YES" if row["diverged"] else "no"]
                cols2=[C['parchment'],C['parchment2'],
                       C['amber'] if row["diverged"] else C['parchment2'],
                       C['green'],
                       C['gold'] if row["g_coin"] else C['parchment3'],
                       C['gold'] if row["o_coin"] else C['parchment3'],
                       C['red'] if row["diverged"] else C['parchment3']]
                hx2=ox+20
                for v,cw,vc in zip(vals,col_w,cols2):
                    surf.blit(F_SMALL.render(v,True,vc),(hx2,ry2)); hx2+=cw
                if ri%2==0:
                    hl=pygame.Surface((ow-40,24),pygame.SRCALPHA)
                    hl.fill((255,255,255,8)); surf.blit(hl,(ox+20,ry2-3))

        # Summary
        diverged_n=sum(1 for r in rows if r["diverged"])
        coins_lost=sum(r["o_coin"]-r["g_coin"] for r in rows if r["diverged"])
        sy=oy+oh-52
        pygame.draw.line(surf,C['amber_dark'],(ox+20,sy-6),(ox+ow-20,sy-6),1)
        summ=f"Divergence points: {diverged_n}   |   Coins lost at divergence: {max(0,coins_lost)}"
        surf.blit(self._t(summ,F_TEXT,C['amber_light']),(ox+20,sy))
        surf.blit(self._t("Greedy picks the best-looking next step. DP looks at the whole grid first.",
                          F_SMALL,C['parchment3']),(ox+20,sy+24))
        close_r=pygame.Rect(ox+ow-140,oy+oh-48,120,36)
        if self._btn("close_div",close_r.x,close_r.y,close_r.w,close_r.h,
                     "Close",bg=C['bg3'],fg=C['parchment2'],font=F_SMALL):
            self.show_diverge=False

    def _divergence_analysis(self):
        R=len(self.board); CC=len(self.board[0])
        rows=[]; g=self.greedy_path; o=self.optimal_path
        for k in range(min(len(g),len(o))-1):
            if g[k]!=o[k]: break
            gp=g[k]; gn=g[k+1]; on_=o[k+1]
            r,c=gp["row"],gp["col"]
            if not (r<R-1 and c<CC-1): continue
            g_dir="DOWN" if gn["row"]>gp["row"] else "RIGHT"
            o_dir="DOWN" if on_["row"]>o[k]["row"] else "RIGHT"
            rows.append({"step":k+1,"pos":f"({r},{c})",
                          "greedy":g_dir,"optimal":o_dir,
                          "g_coin":self.board[gn["row"]][gn["col"]],
                          "o_coin":self.board[on_["row"]][on_["col"]],
                          "diverged":g_dir!=o_dir})
        return rows

    # ── Events ────────────────────────────────────────────────────────────────
    def handle_events(self):
        self._click_ids=set()
        for ev in pygame.event.get():
            if ev.type==pygame.QUIT: self.running=False

            if ev.type==pygame.MOUSEBUTTONDOWN and ev.button==1:
                mx,my=ev.pos
                if self.mode==GameMode.MENU:
                    if pygame.Rect(W-130,14,110,40).collidepoint(mx,my):
                        self._click_ids.add("exit_btn")
                    cw,ch=390,118; gap=28; total=3*cw+2*gap; cx0=(W-total)//2
                    for i in range(3):
                        if pygame.Rect(cx0+i*(cw+gap),178,cw,ch).collidepoint(mx,my):
                            self._click_ids.add(f"mode_{i}")
                    sec_y=178+ch+24; lw=(total-gap)//2; lh=72
                    for i in range(len(self.challenge_levels)):
                        rw=i//2; col=i%2
                        lx=cx0+col*(lw+gap); ly=sec_y+40+rw*(lh+10)
                        if pygame.Rect(lx,ly,lw,lh).collidepoint(mx,my):
                            self._click_ids.add(f"level_{i}")
                    rand_y=sec_y+40+2*(lh+10)+18
                    if pygame.Rect(cx0,rand_y+38,320,48).collidepoint(mx,my):
                        self._click_ids.add("rand_board")
                else:
                    gr=self._game_rects()
                    if self.show_compare:
                        ow,oh=W-80,H-80; ox,oy=40,40
                        if pygame.Rect(ox+ow//2-60,oy+oh-48,120,36).collidepoint(mx,my):
                            self._click_ids.add("close_cmp")
                    elif self.show_diverge:
                        ow,oh=W-100,H-80; ox,oy=50,40
                        if pygame.Rect(ox+ow-140,oy+oh-48,120,36).collidepoint(mx,my):
                            self._click_ids.add("close_div")
                    else:
                        if gr["back"].collidepoint(mx,my):  self._click_ids.add("back")
                        if gr["reset"].collidepoint(mx,my): self._click_ids.add("reset")
                        if self.mode!=GameMode.PLAY:
                            if gr["dp_tbl"].collidepoint(mx,my): self._click_ids.add("dp_tbl")
                        if self.mode==GameMode.PLAY and not self.game_over:
                            if gr["mv_d"].collidepoint(mx,my): self._click_ids.add("mv_d")
                            if gr["mv_r"].collidepoint(mx,my): self._click_ids.add("mv_r")
                        if self.mode==GameMode.PLAY and self.game_over:
                            if gr["cmp"].collidepoint(mx,my): self._click_ids.add("cmp")
                            if gr["div"].collidepoint(mx,my): self._click_ids.add("div")
                            if gr["rep"].collidepoint(mx,my): self._click_ids.add("rep")
                        if self.mode in (GameMode.DP,GameMode.GREEDY):
                            if gr["anim"].collidepoint(mx,my):  self._click_ids.add("anim")
                            if gr["pause"].collidepoint(mx,my): self._click_ids.add("pause")
                            if self.mode==GameMode.GREEDY and self.game_over:
                                if gr["div"].collidepoint(mx,my): self._click_ids.add("div")


            if ev.type==pygame.KEYDOWN:
                if self.mode==GameMode.PLAY and not self.game_over:
                    if ev.key in (pygame.K_DOWN,pygame.K_s):   self.move_robot("down")
                    elif ev.key in (pygame.K_RIGHT,pygame.K_d): self.move_robot("right")
                if ev.key==pygame.K_SPACE and self.is_animating:
                    self.anim_paused=not self.anim_paused
                if ev.key==pygame.K_ESCAPE:
                    self.show_compare=False; self.show_diverge=False

    # ── Main loop ─────────────────────────────────────────────────────────────
    def run(self):
        while self.running:
            self.dt=self.clock.tick(FPS)/1000.0
            self.preview_t+=self.dt
            self.handle_events()
            if self.mode==GameMode.MENU:
                self.draw_menu()
            else:
                self.update_animation()
                self.update_dp_fill()
                self.update_replay()
                if self.bump_flash>0: self.bump_flash=max(0,self.bump_flash-self.dt)
                self.particles=[p for p in self.particles if p.update(self.dt)]
                self.draw_game()
            pygame.display.flip()
        pygame.quit(); sys.exit()

if __name__=="__main__":
    Game().run()