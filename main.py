from robocode_tank_royale.bot_api import Bot
import math

class MyBot(Bot):

    def __init__(self):
        super().__init__()
        self.alvo_x = None
        self.alvo_y = None
        self.alvo_velocidade = 0
        self.alvo_direcao = 0
        self.ultimo_scan = -100
        self.orbita = 1

    def run(self):
        while self.running:
            # Movimento contínuo para frente
            self.set_forward(1000)

            # Se não encontrou inimigo, procura girando o chassi
            if self.alvo_x is None:
                self.set_turn_right(360)
            else:
                # Direção perpendicular ao inimigo: movimento orbital (90 graus)
                bearing = self.bearing_to(self.alvo_x, self.alvo_y)
                direcao_desejada = self.direction + bearing + self.orbita * 90
                giro = self.calc_bearing(direcao_desejada)

                if giro >= 0:
                    self.set_turn_left(giro)
                else:
                    self.set_turn_right(-giro)

                # Se estiver perto das bordas, prioriza voltar ao centro da arena
                margem = 90
                perto_borda = (
                    self.x < margem or
                    self.x > self.arena_width - margem or
                    self.y < margem or
                    self.y > self.arena_height - margem
                )

                if perto_borda:
                    centro = self.direction_to(self.arena_width / 2, self.arena_height / 2)
                    giro_centro = self.calc_bearing(centro)
                    if giro_centro >= 0:
                        self.set_turn_left(giro_centro)
                    else:
                        self.set_turn_right(-giro_centro)

            # Radar continua procurando adversários de forma não bloqueante
            self.set_turn_radar_right(360)
            self.go()

    def on_scanned_bot(self, evento):
        # Guarda os dados observados do inimigo
        self.alvo_x = evento.x
        self.alvo_y = evento.y
        self.alvo_velocidade = evento.speed
        self.alvo_direcao = evento.direction
        self.ultimo_scan = evento.turn_number

        distancia = self.distance_to(evento.x, evento.y)

        # Potência adaptada à distância
        if distancia < 150:
            potencia = 2.5
        elif distancia < 350:
            potencia = 1.8
        else:
            potencia = 1.0

        # Estimativa do tempo de voo do projétil
        velocidade_bala = 20 - 3 * potencia
        tempo_voo = distancia / velocidade_bala

        # Previsão linear da posição futura do oponente
        angulo = math.radians(evento.direction)
        previsto_x = evento.x + math.cos(angulo) * evento.speed * tempo_voo
        previsto_y = evento.y + math.sin(angulo) * evento.speed * tempo_voo

        # Limita a previsão aos limites físicos da arena
        previsto_x = max(18, min(self.arena_width - 18, previsto_x))
        previsto_y = max(18, min(self.arena_height - 18, previsto_y))

        # Calcula o ângulo necessário para apontar a arma
        erro_mira = self.gun_bearing_to(previsto_x, previsto_y)

        # Ajusta o canhão de forma não bloqueante
        if erro_mira > 0:
            self.set_turn_gun_left(erro_mira)
        else:
            self.set_turn_gun_right(-erro_mira)

        # Só dispara quando a mira está suficientemente alinhada
        if abs(erro_mira) <= 5 and self.gun_heat == 0:
            self.set_fire(potencia)

    def on_hit_by_bullet(self, evento):
        # Alterna o sentido orbital após receber um tiro para quebrar a mira do rival
        self.orbita *= -1

    def on_hit_wall(self, evento):
        # Alterna o sentido para tentar se desvencilhar da parede
        self.orbita *= -1

if __name__ == "__main__":
    MyBot().start()

