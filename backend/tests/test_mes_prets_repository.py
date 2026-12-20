"""Lectures de « Mes prêts » : par emprunteur et par propriétaire."""

from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import Item, Reservation, User
from app.repositories.reservation import ReservationRepository


def creer_item(db: Session, proprietaire: User, titre: str) -> Item:
    item = Item(owner_id=proprietaire.id, titre=titre, tarif_jour=Decimal("5"))
    db.add(item)
    db.flush()
    return item


def reserver(db: Session, item: Item, emprunteur: User, debut: date) -> Reservation:
    reservation = Reservation(
        item_id=item.id,
        borrower_id=emprunteur.id,
        date_debut=debut,
        date_fin=debut + timedelta(days=1),
    )
    db.add(reservation)
    db.flush()
    return reservation


def test_lecture_par_emprunteur_filtre_et_trie(
    db: Session, alice: User, bob: User, carol: User
) -> None:
    velo = creer_item(db, alice, "Vélo")
    tente = creer_item(db, alice, "Tente")
    # Créées dans le désordre, avec deux débuts identiques.
    mars = reserver(db, velo, bob, date(2026, 3, 1))
    mai = reserver(db, velo, bob, date(2026, 5, 1))
    janvier = reserver(db, velo, bob, date(2026, 1, 1))
    mai_bis = reserver(db, tente, bob, date(2026, 5, 1))
    reserver(db, tente, carol, date(2026, 6, 1))

    lues = ReservationRepository(db).list_par_emprunteur(bob.id)

    assert lues == [mai_bis, mai, mars, janvier]


def test_lecture_par_proprietaire_filtre_et_trie(
    db: Session, alice: User, bob: User, carol: User
) -> None:
    velo = creer_item(db, alice, "Vélo")
    tente = creer_item(db, alice, "Tente")
    perceuse = creer_item(db, carol, "Perceuse")
    mars = reserver(db, velo, bob, date(2026, 3, 1))
    mai = reserver(db, velo, carol, date(2026, 5, 1))
    janvier = reserver(db, tente, bob, date(2026, 1, 1))
    mai_bis = reserver(db, tente, bob, date(2026, 5, 1))
    reserver(db, perceuse, bob, date(2026, 6, 1))

    lues = ReservationRepository(db).list_par_proprietaire(alice.id)

    assert lues == [mai_bis, mai, mars, janvier]


def test_les_lectures_ne_sont_pas_plafonnees(db: Session, alice: User, bob: User) -> None:
    velo = creer_item(db, alice, "Vélo")
    for jour in range(101):
        reserver(db, velo, bob, date(2026, 1, 1) + timedelta(days=jour))
    repository = ReservationRepository(db)

    assert len(repository.list_par_emprunteur(bob.id)) == 101
    assert len(repository.list_par_proprietaire(alice.id)) == 101
