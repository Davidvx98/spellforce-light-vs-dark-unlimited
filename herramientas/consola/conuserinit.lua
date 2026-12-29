-- Consola de pruebas para la COPIA del juego (juego_prueba/script/conuserinit.lua).
-- Ejecuta script/orden_1.lua, orden_2.lua... segun van apareciendo y deja lo que imprime cada una en script/salida_N.txt.
-- No se usa la consola del juego: congela la partida unos 30 ms por linea, mas de un segundo si es larga, y con mas de 4096 letras lo cierra.
OrdenN, OrdenT = 1, 0
function ConTrigger(paso)
	OrdenT = OrdenT + 1
	if OrdenT < 5 then return end
	OrdenT = 0
	local f, consola = "script/orden_" .. OrdenN .. ".lua", print
	if findfile(f) then
		SalidaF = openfile("script/_salida.tmp", "w")
		print = function(...)
			for i = 1, arg.n do write(SalidaF, tostring(arg[i]), "\t") end
			write(SalidaF, "\n")
		end
		dofile(f)
		print = consola
		closefile(SalidaF)
		rename("script/_salida.tmp", "script/salida_" .. OrdenN .. ".txt")
		OrdenN = OrdenN + 1
	end
end
print("PRUEBA consola lista")
